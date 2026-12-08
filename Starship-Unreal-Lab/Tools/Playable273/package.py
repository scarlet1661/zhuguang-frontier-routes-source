"""Build a separate playable preview; never promote or modify an old test package."""
import ctypes, datetime, importlib.util, json, os, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
TOOLS=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('arrival272',TOOLS/'World272/shipping.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
base=old.base; LAB=old.LAB; HOST=old.HOST; SOURCE=old.SOURCE
read=old.read;write=old.write;sha=old.sha;guard=old.guard
OUT=old.E/'Playable273-20261031'
DEST=LAB/'Builds/Wayfarer-Playable-273'

def source_hashes(root):
    return {p.relative_to(root/SOURCE).as_posix():sha(p) for p in (root/SOURCE).rglob('*') if p.is_file()}

def prepare():
    assert not (OUT/'plan.json').exists() and not DEST.exists()
    old.paths(); old.production()
    assert read(old.E/'Arrival272-20261031/review.json')['gpuVerified']
    assert not guard.player_activity(guard.processes()),'Player active; preparation may be retried after exit'
    query="Get-CimInstance Win32_Process | Where-Object {$_.Name -in @('dotnet.exe','UnrealEditor-Cmd.exe','WayfarerCandidate-Win64-Shipping.exe')} | Select-Object -ExpandProperty CommandLine"
    active=subprocess.run(['powershell','-NoProfile','-Command',query],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    assert str(HOST).lower() not in active.stdout.decode(errors='replace').lower()
    assert HOST.resolve().parent==base.TEMP.resolve() and shutil.disk_usage(HOST).free>20*1024**3
    OUT.mkdir(parents=True,exist_ok=True)
    backup=OUT/'host-before'
    shutil.copytree(HOST/SOURCE,backup/'Source')
    shutil.copytree(HOST/'Config',backup/'Config')
    for name in ('world272-shipping-marker.json','WayfarerCandidate.uproject'):
        shutil.copy2(HOST/name,backup/name)
    # Exact current runtime, without the isolated station audit override.
    shutil.copytree(LAB/SOURCE,HOST/SOURCE,dirs_exist_ok=True)
    save=HOST/SOURCE/'WayfarerRuntime/Private/WayfarerSaveStore.cpp'
    text=save.read_text('utf-8-sig')
    before='FPaths::ProjectSavedDir()/TEXT("WayfarerRuntime/campaign-unreal.json")'
    after='FPaths::ProjectDir()/TEXT("PlayerData/campaign-unreal.json")'
    assert text.count(before)==1
    save.write_text(text.replace(before,after),'utf-8')
    # Only this independently distributed preview changes its save location.
    # Even launching its inner EXE directly cannot touch the desktop campaign.
    plan=dict(task='MAIN273',purpose='standalone-playable-preview',host=str(HOST),candidate=str(DEST),
        testOnly=False,desktopEligible=False,sourceHashes=source_hashes(LAB),
        hostSourceHashes=source_hashes(HOST),sourceChange={'file':str(save.relative_to(HOST)),
        'before':before,'after':after},configHashes={p.name:sha(p) for p in (HOST/'Config').glob('*.ini')},
        inheritedEvidence=str(old.E/'Arrival272-20261031/review.json'),personalSaveAccessed=False,
        desktopUpdated=False,productionHashes=old.production())
    write(OUT/'plan.json',plan);write(HOST/'playable273-marker.json',plan)
    print('Prepared separate playable Shipping preview',DEST,flush=True)

def paths():
    p=read(OUT/'plan.json');assert p==read(HOST/'playable273-marker.json')
    assert p['candidate']==str(DEST) and p['purpose']=='standalone-playable-preview'
    assert source_hashes(LAB)==p['sourceHashes'] and source_hashes(HOST)==p['hostSourceHashes']
    assert all(sha(HOST/'Config'/n)==h for n,h in p['configHashes'].items())
    assert all(sha(LAB/n)==h for n,h in p['productionHashes'].items())
    return HOST,DEST

def build():
    paths()
    # Reuse the no-window, no-GPU Shipping cook machinery, with a new identity.
    base.OUT=OUT;base.paths=paths;base.build()
    root=DEST/'Windows'
    launcher_source=Path(__file__).with_name('Launcher.cs')
    launcher_manifest=Path(__file__).with_name('launcher.manifest')
    compiler=Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')
    args=[str(compiler),'/nologo','/target:winexe','/platform:x64','/optimize+',
        '/win32manifest:'+str(launcher_manifest),'/reference:System.Windows.Forms.dll',
        '/out:'+str(root/'逐光.exe'),str(launcher_source)]
    r=subprocess.run(args,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (OUT/'launcher-build.txt').write_bytes(r.stdout+r.stderr);assert r.returncode==0
    base.manifest(root/'逐光.exe')
    (root/'开始游玩.txt').write_text('逐光 · 可玩预览版 273\n\n双击“逐光.exe”，在游戏里选择“进入游戏”。\n无需打开 Unreal。请保留整个文件夹，不能只移动 EXE。\n\nWASD 移动；鼠标转向；E 交互；V 切换视角；Tab 航线与经营；C 导航接管；Esc 菜单。\n退出请使用菜单里的“保存并退出”。\n\n本预览版从新进度开始，存档在 WayfarerCandidate/PlayerData。\n不会读取或覆盖当前桌面版及 Unity 的存档。\n这是当前源码的独立预览，完整发布验收仍在进行；默认关闭的机器人、实验航路和站点候选未强制启用。\n','utf-8-sig')
    static=read(OUT/'static.json')
    static.update(testOnly=False,desktopEligible=False,purpose='standalone-playable-preview',
        launcher=str(root/'逐光.exe'),portableSave='WayfarerCandidate/PlayerData/campaign-unreal.json',
        hashes={p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file()})
    write(OUT/'static.json',static);paths()
    print('Playable preview packaged:',root/'逐光.exe',flush=True)

if __name__=='__main__':
    assert guard.normal_token(guard.kernel.GetCurrentProcess())
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert len(sys.argv)==2 and sys.argv[1] in ('prepare','build')
    {'prepare':prepare,'build':build}[sys.argv[1]]()
