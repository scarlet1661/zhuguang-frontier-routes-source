"""Reuse the existing isolated QA host for fixed no-window lighting captures."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import ctypes
import atexit

lab = Path(__file__).resolve().parents[1]
qa = Path(os.environ['TEMP']) / 'WayfarerStartupQA/20261023-162604-eead6085'
parser = argparse.ArgumentParser()
parser.add_argument('--build-status', required=True)
parser.add_argument('--reuse-assets', action='store_true', help='Keep the exact previously verified QA asset snapshot; update only the compiled QA module.')
args = parser.parse_args()
receipt_path = (lab / args.build_status).resolve()
assert receipt_path.is_relative_to(lab / 'Automation/Evidence')
receipt = json.loads(receipt_path.read_text(encoding='utf-8-sig'))
assert receipt['task'] == 'BuildRuntime' and receipt['state'] == 'completed' and receipt['exitCode'] == 0
build = Path(receipt['package']).resolve()
assert build.is_relative_to(Path(os.environ['TEMP']) / 'WayfarerRuntimeBuild')
assert qa.is_dir() and (qa / 'WayfarerStartupQA.uproject').is_file()

# Share the same exclusive lease as the preview runner before touching QA files.
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
kernel32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                               ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
kernel32.CreateFileW.restype = ctypes.c_void_p
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
lease = kernel32.CreateFileW(str(qa / 'Automation/headless.lock'), 0xC0000000, 0, None, 4, 0x80, None)
if lease == ctypes.c_void_p(-1).value:
    raise OSError(ctypes.get_last_error(), 'QA host is locked; preserve active work')
atexit.register(kernel32.CloseHandle, lease)
powershell = Path(os.environ['USERPROFILE']) / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
environment = os.environ.copy()
environment['WAYFARER_PREVIEW_HOST'] = str(qa).replace('\\', '/')
check = subprocess.run([str(powershell), '-NoProfile', '-Command',
    "$ErrorActionPreference='Stop'; try { $busy=Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'\" | Where-Object {$_.CommandLine -and $_.CommandLine.Replace('\\','/').Contains($env:WAYFARER_PREVIEW_HOST)}; } catch { $busy=@(Get-Process -ErrorAction Stop | Where-Object {$_.ProcessName -in @('UnrealEditor','UnrealEditor-Cmd')}) }; if($busy){exit 3}"],
    env=environment, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
assert check.returncode == 0, 'QA process check failed or editor is open; no QA files changed'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()

# Explicitly preserve the installed project module; only QA receives this binary.
for src in (lab / 'Plugins/WayfarerRuntime/Source').rglob('*'):
    if src.is_file():
        compiled = build / src.relative_to(lab)
        assert compiled.is_file() and sha(src) == sha(compiled), f'Stale build: {src.name}'

files = []
sources = []
if args.reuse_assets:
    prior=json.loads((lab/'Automation/Evidence/lighting-preview-host.json').read_text(encoding='utf-8'))
    assert Path(prior['host'])==qa
    files=[item for item in prior['files'] if not item['path'].startswith('Plugins/WayfarerRuntime/Binaries/')]
else:
    sources = list((lab / 'Content').rglob('*')) + list((lab / 'SourceData').rglob('*.json'))
    sources += [lab / 'Config/DefaultEngine.ini', lab / 'Plugins/WayfarerRuntime/WayfarerRuntime.uplugin']
for src in sources:
    if not src.is_file():
        continue
    relative = src.relative_to(lab)
    dest = qa / relative
    digest = sha(src)
    if not dest.is_file() or sha(dest) != digest:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    files.append({'path':relative.as_posix(), 'sha256':digest})

for src in (build / 'Plugins/WayfarerRuntime/Binaries/Win64').iterdir():
    if src.is_file():
        relative = src.relative_to(build)
        dest = qa / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        files.append({'path':relative.as_posix(), 'sha256':sha(src)})
modules=json.loads((qa/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor.modules').read_text())
engine=json.loads(Path('C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.modules').read_text())
assert modules['BuildId']==engine['BuildId']
plan = {'host': str(qa), 'buildStatus': args.build_status, 'files': files,
        'personalSavesCopied': False, 'installedModuleChanged': False, 'gpuWindow': False}
(lab / 'Automation/Evidence/lighting-preview-host.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
print(json.dumps({'host':str(qa),'verifiedFiles':len(files),'installedModuleChanged':False}))
