"""Fixed Shipping acceptance with ordinary-user, window and socket observation.

Only synthetic fixture paths are passed to the actual shipped executable. No
ShellExecute, OS input, registry/firewall writes, bootstrapper or installer.
"""
import ctypes
import datetime
import hashlib
import json
import shutil
import struct
import subprocess
import time
import uuid
from ctypes import wintypes as W
from pathlib import Path
from verify_player_package import manifest
from gpu_load import GpuLoad

LAB = Path(__file__).resolve().parents[1]
E = LAB / 'Automation/Evidence'
def read(path):
    # Unreal SaveStringToFile uses UTF-16 when the receipt includes a CJK path.
    data = path.read_bytes()
    encoding = 'utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
    return json.loads(data.decode(encoding))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
kernel = ctypes.WinDLL('kernel32', use_last_error=True)
advapi = ctypes.WinDLL('advapi32', use_last_error=True)
user = ctypes.WinDLL('user32', use_last_error=True)
ip = ctypes.WinDLL('iphlpapi', use_last_error=True)
kernel.GetCurrentProcess.restype = W.HANDLE
kernel.CloseHandle.argtypes = [W.HANDLE]
advapi.OpenProcessToken.argtypes = [W.HANDLE, W.DWORD, ctypes.POINTER(W.HANDLE)]
advapi.GetTokenInformation.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD)]


def normal_token(handle):
    token = W.HANDLE()
    assert advapi.OpenProcessToken(handle, 8, ctypes.byref(token)), 'Cannot inspect process token'
    try:
        elevated, size = W.DWORD(), W.DWORD()
        assert advapi.GetTokenInformation(token, 20, ctypes.byref(elevated), 4, ctypes.byref(size))
        return elevated.value == 0
    finally:
        kernel.CloseHandle(token)


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [('dwSize', W.DWORD), ('cntUsage', W.DWORD), ('pid', W.DWORD),
                ('heap', ctypes.c_size_t), ('module', W.DWORD), ('threads', W.DWORD),
                ('parent', W.DWORD), ('priority', W.LONG), ('flags', W.DWORD), ('name', W.WCHAR * 260)]


kernel.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]
kernel.CreateToolhelp32Snapshot.restype = W.HANDLE
kernel.Process32FirstW.argtypes = [W.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
kernel.Process32NextW.argtypes = [W.HANDLE, ctypes.POINTER(PROCESSENTRY32)]


_last_process_metadata = {}

def processes():
    global _last_process_metadata
    handle = kernel.CreateToolhelp32Snapshot(2, 0)
    assert handle not in (None, ctypes.c_void_p(-1).value), 'Process snapshot unavailable'
    try:
        row = PROCESSENTRY32(); row.dwSize = ctypes.sizeof(row)
        found = kernel.Process32FirstW(handle, ctypes.byref(row)); result = {}; metadata = {}
        while found:
            result[row.pid] = row.name.lower()
            metadata[row.pid] = dict(pid=row.pid, name=row.name.lower(), parent=row.parent)
            found = kernel.Process32NextW(handle, ctypes.byref(row))
        _last_process_metadata = metadata
        return result
    finally:
        kernel.CloseHandle(handle)


def require_no_authorization(snapshot, output, owned_pid=None):
    """Capture the exact failing snapshot before stopping; never allow-list UAC.

    Names/PIDs/ancestry only: no command lines, titles, account data or OS input.
    A consent process is not proof that a visible prompt was shown by our game.
    """
    ids = [pid for pid, name in snapshot.items() if name == 'consent.exe']
    if not ids:
        return
    records = []
    for pid in ids:
        chain = []; seen = set(); current = pid
        for _ in range(6):
            if current in seen:
                break
            seen.add(current)
            row = _last_process_metadata.get(current)
            if row is None:
                chain.append(dict(pid=current, name='unavailable', parent=None)); break
            chain.append(dict(row)); current = row['parent']
            if not current:
                break
        records.append(dict(pid=pid, ancestry=chain, ownedGameInObservedAncestry=owned_pid in seen if owned_pid else False))
    write(output, dict(at=datetime.datetime.now().astimezone().isoformat(), ownedPid=owned_pid,
                       authorizationProcesses=records, visiblePromptConfirmed=False,
                       candidateAttributionConfirmed=False, stopWithoutInteracting=True))
    raise AssertionError('Authorization process observed; snapshot retained; stop without interacting')


CALLBACK = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
user.EnumWindows.argtypes = [CALLBACK, W.LPARAM]
user.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]


def windows(pid):
    count = 0
    @CALLBACK
    def visit(hwnd, unused):
        nonlocal count
        owner = W.DWORD(); user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            count += 1
        return True
    assert user.EnumWindows(visit, 0), ('Window observation unavailable', ctypes.get_last_error())
    return count


def endpoints(pid):
    result = []
    for protocol, function, cls, sizes in (
        ('tcp', ip.GetExtendedTcpTable, 5, ((2, 24, 20, 8, 0), (23, 56, 52, 20, 48))),
        ('udp', ip.GetExtendedUdpTable, 1, ((2, 12, 8, 4, None), (23, 28, 24, 20, None)))
    ):
        function.argtypes = [ctypes.c_void_p, ctypes.POINTER(W.DWORD), W.BOOL, W.ULONG, ctypes.c_int, W.ULONG]
        function.restype = W.DWORD
        for family, stride, pid_offset, port_offset, state_offset in sizes:
            size = W.DWORD()
            rc = function(None, ctypes.byref(size), False, family, cls, 0)
            assert rc in (0, 122), ('Cannot size network table', protocol, family, rc)
            for retry in range(4):
                buffer = ctypes.create_string_buffer(max(size.value, 4))
                rc = function(buffer, ctypes.byref(size), False, family, cls, 0)
                if rc != 122: break
            assert rc == 0, ('Cannot observe network endpoints', protocol, family, rc)
            data = buffer.raw; count = struct.unpack_from('<I', data)[0]
            assert 4 + stride * count <= len(data)
            for index in range(count):
                offset = 4 + index * stride
                if struct.unpack_from('<I', data, offset + pid_offset)[0] != pid: continue
                state = struct.unpack_from('<I', data, offset + state_offset)[0] if state_offset is not None else None
                result.append(dict(protocol=protocol, ipv=4 if family == 2 else 6,
                                   port=struct.unpack_from('>H', data, offset + port_offset)[0], state=state))
    return result


def write(path, value):
    temporary = path.with_suffix('.pending')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    # A reader/indexer may briefly hold a Windows handle without delete sharing.
    # Retry only that atomic evidence replacement, never restart a game process
    # or relax its window/token/network checks. Permanent failure still aborts.
    for attempt in range(6):
        try:
            temporary.replace(path)
            return
        except PermissionError as error:
            if error.winerror not in (5, 32) or attempt == 5:
                raise
            time.sleep(.1 * (2 ** attempt))


def security_events(since, exe, output):
    powershell = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
    result = subprocess.run([str(powershell), '-NoProfile', '-File', str(LAB / 'Tools/Read-LaunchSecurityEvents.ps1'),
                             '-Since', since, '-Executable', str(exe), '-Output', str(output)],
                            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, shell=False, timeout=30)
    assert result.returncode == 0, ('Security event reader failed', result.stderr.decode('utf-8', errors='replace'))
    data = read(output)
    assert data['readable'] and all(c['readable'] and c['enabled'] for c in data['channels'].values())
    assert not data['firewallEvents'], 'Candidate firewall authorization event observed'
    assert data['uacEventCount'] == 0, 'UAC events appeared during acceptance; stop for attribution'
    return data


def player_activity(snapshot, owned_pid=None):
    known = {'discovery.exe', 'arknights.exe', 'endfield.exe', 'starrail.exe', 'escapefromtarkov.exe', 'genshinimpact.exe', 'yuanshen.exe', 'nikke.exe', 'client-win64-shipping.exe'}
    busy = [{'pid': pid, 'name': name} for pid, name in snapshot.items()
            if pid != owned_pid and (name.startswith('wayfarercandidate') or name in known)]
    bridge = LAB / 'Automation/editor-status.json'
    if bridge.exists() and time.time() - bridge.stat().st_mtime < 15:
        state = read(bridge)
        if state.get('playing') or state.get('play') or state.get('isPlaying'):
            busy.append({'name': 'Unreal Play', 'pid': state.get('pid')})
    return busy

def wait_for_low_gpu():
    """A bounded prerequisite, not a background automation or process stopper."""
    out = E / 'FramePacing' / ('gpu-gate-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    data = dict(task='MAIN-136', state='waiting', thresholdPercent=15, consecutiveSeconds=20,
                timeoutSeconds=900, samples=[], noProcessesAltered=True)
    reader = GpuLoad(); started = time.monotonic(); low_since = None
    try:
        while time.monotonic()-started < 900:
            assert not (LAB / 'Automation/stop-shipping-acceptance').exists(), 'Stop requested during GPU gate'
            snapshot = processes()
            if player_activity(snapshot):
                data.update(state='deferred-player-active', playerActivity=player_activity(snapshot)); raise RuntimeError('Player is active: defer GPU acceptance')
            assert 'consent.exe' not in snapshot.values(), 'Authorization process appeared'
            time.sleep(1); now = time.monotonic(); sample = reader.sample()
            sample.update(seconds=round(now-started,3),at=datetime.datetime.now().astimezone().isoformat()); data['samples'].append(sample)
            if sample['externalBusyPercent'] <= 15:
                if low_since is None: low_since = now
                if now-low_since >= 20:
                    data.update(state='ready',elapsedSeconds=now-started);write(out,data);return out
            else: low_since = None
            if len(data['samples'])%30==0:
                write(out,data);print('Waiting for low GPU load; no applications changed. External busy: '+str(sample['externalBusyPercent'])+'%',flush=True)
        data['state']='deferred-high-load';raise RuntimeError('GPU remained busy: no client launched; preserve user applications')
    finally:
        reader.close();write(out,data)


def run():
    assert normal_token(kernel.GetCurrentProcess()), 'No Windows administrator token permitted'
    approval_path = LAB / 'Automation/shipping-acceptance-authorization.json'
    approval = read(approval_path)
    assert approval['scope'] in ('fixed-shipping-0-9','fixed-shipping-presentation-5-9','fixed-shipping-presentation-7-9','fixed-shipping-signage-framing-5-9','fixed-shipping-footer-5-9','fixed-shipping-hangar-5-9','fixed-shipping-hangar-text-5-9','fixed-shipping-stellar-10-11','fixed-shipping-trade-12-13','fixed-shipping-medicine-14-15','fixed-shipping-console-16','fixed-shipping-console-shadow-17','fixed-shipping-cockpit-18','fixed-shipping-mine-19-20','fixed-shipping-player-21','fixed-shipping-engineer-22','fixed-shipping-crew-21-23','fixed-shipping-interface-24-25','fixed-shipping-repair-26-27','fixed-shipping-flight-10-11','fixed-shipping-flight-visual-28-29','fixed-shipping-robot-30') and not approval.get('consumed')
    desktop259 = approval.get('task')=='MAIN259'
    client266 = approval.get('task')=='MAIN266'
    if client266:
        from Client266 import check, OUT as out266
        plan266=check()
        assert approval['scope'] in ('fixed-shipping-0-9','fixed-shipping-crew-21-23','fixed-shipping-repair-26-27','fixed-shipping-flight-visual-28-29')
        assert approval['verifierSha256']==sha(Path(__file__))
        assert plan266==read(out266/'plan.json')
        assert read(E/'runtime-package-verification.json')==read(out266/'runtime-package-verification.json')
        assert read(E/'player-package-verification.json')==read(out266/'player-package-verification.json')
    resume259 = desktop259 and approval['scope']=='fixed-shipping-presentation-7-9'
    if desktop259:
        from Release259 import check
        check()
        assert approval['scope'] in ('fixed-shipping-0-9','fixed-shipping-presentation-5-9','fixed-shipping-presentation-7-9','fixed-shipping-flight-visual-28-29','fixed-shipping-crew-21-23','fixed-shipping-repair-26-27')
        assert approval['verifierSha256']==sha(Path(__file__))
    robot239 = approval['scope']=='fixed-shipping-robot-30'
    visual237 = approval['scope']=='fixed-shipping-flight-visual-28-29'
    flight_only = approval['scope']=='fixed-shipping-flight-10-11'
    repair_only = approval['scope']=='fixed-shipping-repair-26-27'
    repair_resolution = approval.get('resolution') if repair_only or flight_only or visual237 or robot239 else None
    if repair_only or flight_only or visual237 or robot239: assert repair_resolution in ([1920,1080],[1280,720])
    interface_only = approval['scope']=='fixed-shipping-interface-24-25'
    engineer_only = approval['scope'] == 'fixed-shipping-engineer-22'
    engineer_r3 = engineer_only and approval.get('task') in ('MAIN219','MAIN222')
    crew_only = approval['scope'] == 'fixed-shipping-crew-21-23'
    player_only = crew_only or approval['scope'] == 'fixed-shipping-player-21'
    mine_only = approval['scope'] == 'fixed-shipping-mine-19-20'
    cockpit_only = approval['scope'] == 'fixed-shipping-cockpit-18'
    shadow_only = approval['scope'] == 'fixed-shipping-console-shadow-17'
    console_only = shadow_only or approval['scope'] == 'fixed-shipping-console-16'
    medicine_only = approval['scope'] == 'fixed-shipping-medicine-14-15'
    trade_only = approval['scope'] == 'fixed-shipping-trade-12-13'
    stellar_only = flight_only or approval['scope'] == 'fixed-shipping-stellar-10-11'
    hangar_text = approval['scope'] == 'fixed-shipping-hangar-text-5-9'
    hangar_only = hangar_text or approval['scope'] == 'fixed-shipping-hangar-5-9'
    footer_only = approval['scope'] == 'fixed-shipping-footer-5-9'
    framing_only = footer_only or approval['scope'] == 'fixed-shipping-signage-framing-5-9'
    presentation_only = resume259 or hangar_only or framing_only or approval['scope'] == 'fixed-shipping-presentation-5-9'
    assert approval.get('lowGpuGate') is True, 'Current task requires explicit low-GPU-load gate'
    receipt = read(E / 'runtime-package-verification.json')
    static = read(E / 'player-package-verification.json')
    assert receipt['passed'] and receipt['configuration'] == 'Shipping' and static['passed']
    if console_only or cockpit_only or engineer_only:
        directory = E / ('EngineerLOD222-20261029' if engineer_only and approval.get('task')=='MAIN222' else 'EngineerCharacterR3-20261028' if engineer_r3 else 'EngineerCharacterR2-20261028' if engineer_only else 'CockpitBatches-20261028' if cockpit_only else 'ConsolePlayer-20261027')
        scope = read(directory / 'scope.json')
        plan = read(directory / 'plan.json')
        assert scope['passed'] and scope['isolatedAuditOnly'] and scope['productionAssetsUnchanged'] and not scope['desktopEligible']
        assert receipt['host'] == plan['host'] and plan['testOnly']
    if interface_only:
        assert approval.get('task')=='MAIN226'
        plan226=read(E/'runtime-package-plan.json');assert plan226['task']=='MAIN226-interface-package' and receipt['host']==plan226['host'] and not receipt.get('testOnly')
        cpu=LAB/plan226['buildStatus'];assert cpu.resolve().is_relative_to(E/'Interface226-20261029')
        assert read(cpu.parent/'status.json')['passed'] and read(cpu.parent/'status.json')['productionUnchanged']
        for name in ('interface225-verification.json','interface226-verification.json'):assert read(cpu.parent/name)['passed']
        for source in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
            if source.is_file():assert sha(source)==sha(Path(receipt['host'])/source.relative_to(LAB))
        for rel,digest in plan226['uiAssets'].items():assert sha(Path(receipt['host'])/rel)==digest
        if plan226.get('signAssets'):
            assert len(plan226['signAssets'])==23 and plan226['interfaceViews']==55
            assert read(E/'Interface227-20261029/native-review.json')['passed']
            for rel,digest in plan226['signAssets'].items():assert sha(Path(receipt['host'])/rel)==digest
    if repair_only and not (desktop259 or client266):
        assert approval.get('task')=='MAIN232'
        plan232=read(E/'runtime-package-plan.json')
        assert plan232['task']=='MAIN232-repair-package' and receipt['host']==plan232['host'] and not receipt.get('testOnly')
        cpu=LAB/plan232['buildStatus'];assert cpu.resolve().is_relative_to(E/'RepairUI231-20261029')
        run=read(cpu.parent/'status.json');assert run['task']=='MAIN231' and run['passed'] and run['productionUnchanged'] and run['pid'] is None
        for name in ('interface231-verification.json','repair230-verification.json'):assert read(cpu.parent/name)['passed']
        assert plan232['repairViews']==21
        for source in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
            if source.is_file():assert sha(source)==sha(Path(receipt['host'])/source.relative_to(LAB))
        for group in ('uiAssets','signAssets'):
            for rel,digest in plan232[group].items():assert sha(Path(receipt['host'])/rel)==digest
    if flight_only:
        assert approval.get('task')=='MAIN233'
        flight_plan=read(E/'runtime-package-plan.json')
        assert flight_plan['task']=='MAIN233-flight-package' and receipt['host']==flight_plan['host'] and not receipt.get('testOnly')
        cpu=LAB/flight_plan['buildStatus'];assert cpu.resolve().is_relative_to(E/'Flight233-20261029')
        run=read(cpu.parent/'status.json');assert run['task']=='MAIN233' and run['passed'] and run['productionUnchanged'] and run['pid'] is None
        assert read(cpu.parent/'flight233-verification.json')['passed']
        for source in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
            if source.is_file():assert sha(source)==sha(Path(receipt['host'])/source.relative_to(LAB))
    if visual237 and not (desktop259 or client266):
        assert approval.get('task')=='MAIN237'
        p237=read(E/'runtime-package-plan.json')
        assert p237['task']=='MAIN237-flight-visual-package' and p237['testOnly'] and not p237['desktopEligible']
        assert receipt['testOnly'] and receipt['host']==p237['host']
        cpu=LAB/p237['buildStatus'];assert cpu.resolve().is_relative_to(E/'FlightVisuals237-20261030')
        run=read(cpu.parent/'status.json');assert run['passed'] and run['productionUnchanged'] and run['pid'] is None
        assert read(cpu.parent/'flight-visual237-verification.json')['passed']
        for source in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
            if source.is_file():assert sha(source)==sha(Path(receipt['host'])/source.relative_to(LAB))
        for rel,digest in p237['flightAssets'].items():assert sha(Path(receipt['host'])/rel)==digest
        assert sha(Path(receipt['host'])/'Config/DefaultGame.ini')==p237['flightConfigSha256']
    if robot239:
        assert approval.get('task') in ('MAIN239','MAIN245')
        robot245=approval['task']=='MAIN245'
        rp=read(E/'runtime-package-plan.json');assert rp['task']==('MAIN245-robot-package' if robot245 else 'MAIN239-robot-package') and rp['testOnly'] and not rp['desktopEligible']
        assert receipt['testOnly'] and receipt['host']==rp['host'] and rp['robotViews']==35
        cpu=LAB/rp['buildStatus'];assert cpu.resolve().is_relative_to(E/('RobotDuty243-20261030' if robot245 else 'RobotP1239-20261030'))
        if robot245:
            duty=read(cpu.parent/'engineer-runtime-verification.json')['robot239']['duty243']
            assert duty['passed'] and len(duty['checks'])==32 and read(cpu.parent/'status.json')['passed']
            for rel,h in rp['robotCpuBufferAssets'].items():assert sha(Path(receipt['host'])/rel)==h
        else:
            proof=read(cpu.parent/'gpu-inspection-scope.json');assert proof['visualInspectionMayProceed'] and not proof['installationAllowed'] and sha(cpu.parent/'gpu-inspection-scope.json')==rp['robotScopeSha256']
            assert sha(cpu.parent/'engineer-runtime-verification.json')==proof['cpuReportSha256']
        run=read(cpu.parent/'status.json');assert run['productionUnchanged'] and run['pid'] is None
        for source in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
            if not source.is_file():continue
            dest=Path(receipt['host'])/source.relative_to(LAB)
            if source.name=='WayfarerPackageAudit.cpp':assert sha(source)==rp['robotAuditBaseSha256'] and sha(dest)==rp['robotAuditSha256']
            else:assert sha(source)==sha(dest)
        for rel,digest in rp['robotAssets'].items():assert sha(Path(receipt['host'])/rel)==digest
        assert sha(Path(receipt['host'])/('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot245.inl' if robot245 else 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRobot239.inl'))==rp['robotIncludeSha256']==sha(LAB/('Tools/Robot245-runtime.inc' if robot245 else 'Tools/Robot239-runtime.inc'))
        assert sha(Path(receipt['host'])/'Config/DefaultGame.ini')==rp['robotConfigSha256']
    if crew_only and not (desktop259 or client266):
        assert approval.get('task') == 'MAIN223'
        install = read(E / 'EngineerInstall223-20261029/installed.json')
        plan223 = read(E / 'runtime-package-plan.json')
        assert install['installed'] and install['assetCount'] == 12 and not receipt.get('testOnly')
        assert receipt['host'] == plan223['host']
        for relative, digest in install['assets'].items():
            assert sha(LAB/relative) == digest == sha(Path(receipt['host'])/relative)
        for source in (LAB/'Plugins/WayfarerRuntime/Source').rglob('*'):
            if source.is_file(): assert sha(source) == sha(Path(receipt['host'])/source.relative_to(LAB))
    root = Path(receipt['candidate']).resolve()
    assert root.is_relative_to(LAB / 'Builds') and root.name.startswith('Unreal-Candidate-')
    exe = root / 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    assert sha(exe) == approval['executableSha256']
    assert Path(static['executable']) == exe and not static['windowsSecuritySettingsChanged']
    for name, expected in receipt['fileHashes'].items(): assert sha(root / name) == expected, name
    manifest(exe)
    snapshot = processes()
    assert not any(n.startswith('wayfarercandidate') or n == 'consent.exe' for n in snapshot.values()), 'Existing player/authorization process; do not interfere'
    windows(0)  # Observation permission must work before the first game launch.
    endpoints(0)  # Fail before launching when socket observation is unavailable.
    gate = wait_for_low_gpu()
    for name, expected in receipt['fileHashes'].items(): assert sha(root / name) == expected, name
    identifier = uuid.uuid4().hex
    fixture = root / ('WayfarerCandidate/Automation/Verification/save_package_' + identifier)
    assert not fixture.exists()
    (fixture / 'UserData').mkdir(parents=True)
    baseline = None
    if presentation_only:
        # MAIN-138 narrowly reuses an already validated SYNTHETIC checkpoint.
        # Only new mesh material references differ; runtime source/config identity
        # was verified independently. Never read a player or arbitrary save path.
        if desktop259:
            from Release259 import retained_flow, retained_ui
            baseline,prior,seed=retained_ui() if resume259 else retained_flow()
        elif hangar_only:
            # MAIN-140 uses only MAIN-139's known synthetic post-soak seed. No
            # ordinary save path or arbitrary external fixture can be provided.
            baseline = E / 'ShippingAcceptance/20261024-155608-8ed21cd1'
            prior = read(baseline / 'status.json')
            scope = read(E / ('hangar-text-scope.json' if hangar_text else 'hangar-lighting-scope.json'))
            plan = read(E / 'runtime-package-plan.json')
            assert prior['passed'] and len(prior['phases']) == 10 and all(p['passed'] for p in prior['phases'])
            assert prior['executableSha256'] == 'a07c3b5c3e804374b19df9118e0fe35786c3856027d666823bdcc27ec4d423a1'
            assert scope['passed'] and scope['allAssetsIdentical'] and scope['gameplayCodeIdentical']
            if hangar_text:
                assert scope['onlyHangarDisplayAndAuditChanged'] and scope['runtimeConfigIdentical']
            else:
                assert scope['onlyHighBayGainAndFixedCapturesChanged'] and scope['cabinAndExposureConfigIdentical']
            assert scope['newHost'] == plan['host'] and scope['candidate'] == str(root) and scope['executableSha256'] == sha(exe)
            seed = Path(prior['fixture']).resolve()
            assert seed == LAB / 'Builds/Unreal-Candidate-20261024-155000-3643001d/WayfarerCandidate/Automation/Verification/save_package_8ed21cd15554446fa7998eae3ea1a301'
        elif framing_only:
            # Fixed MAIN-138 seed; scoped test eyes and optional footer backing only.
            baseline = E / 'ShippingAcceptance/20261024-145135-a4a21260'
            prior = read(baseline / 'status.json')
            scope = read(E / ('stage0-footer-scope.json' if footer_only else 'stage0-camera-scope.json'))
            plan = read(E / 'runtime-package-plan.json')
            assert prior['passed'] and len(prior['phases']) == 10 and all(p['passed'] for p in prior['phases'])
            assert prior['executableSha256'] == 'c9fe45f81b734ece0bed38ce424eb8efea1fb94d707f850c808bfd6e624edaec'
            assert scope['passed'] and scope['allAssetsIdentical']
            if footer_only:
                assert scope['onlyFooterBackgroundAndThreeAuditEyesChanged'] and scope['gameplayCodeIdentical']
            else:
                assert scope['onlyThreeAuditCameraEyesChanged'] and scope['productionCodeIdentical']
            assert scope['runtimeConfigIdentical'] and scope['newHost'] == plan['host'] and scope['candidate'] == str(root)
            assert scope['executableSha256'] == sha(exe)
            seed = Path(prior['fixture']).resolve()
            assert seed == LAB / 'Builds/Unreal-Candidate-20261024-140645-42119e81/WayfarerCandidate/Automation/Verification/save_package_a4a21260ab554ce6b913f1fc795c92e0'
        else:
            baseline = E / 'ShippingAcceptance/20261024-130459-f2331263'
            prior = read(baseline / 'status.json')
            scope = read(E / 'stage0-bindings-scope.json')
            plan = read(E / 'runtime-package-plan.json')
            assert prior['passed'] and len(prior['phases']) == 10
            assert all(p['passed'] for p in prior['phases'])
            assert scope['passed'] and scope['only21NewMeshMaterialBindingsChanged']
            assert scope['gameplaySourceAndRuntimeConfigurationIdentical'] and scope['newHost'] == plan['host']
            assert Path(prior['candidate']).name == 'Unreal-Candidate-20261024-125942-cfcc3bd0'
            seed = Path(prior['fixture']).resolve()
            assert seed == LAB / 'Builds/Unreal-Candidate-20261024-125942-cfcc3bd0/WayfarerCandidate/Automation/Verification/save_package_f2331263de32438596c49b4394ad340a'
        assert all(sha(seed / f'state-{i}.json') == sha(seed / 'state-4.json') for i in (range(5,6) if desktop259 else range(5,10)))
        assert read((E / 'ShippingAcceptance/20261031-002502-27f62cf3' if resume259 else baseline) / 'phase-4.json')['soakMetrics']['passed']
        seed_names=('campaign-unreal.json','campaign-unreal.json.bak','state-4.json','state-6.json') if resume259 else ('campaign-unreal.json','campaign-unreal.json.bak','state-4.json')
        for name in seed_names:
            shutil.copy2(seed / name, fixture / name)
            assert sha(seed / name) == sha(fixture / name)
        write(fixture / 'synthetic-seed-provenance.json', dict(source=str(seed),sourceEvidence=str(baseline),
              files={n:sha(fixture/n) for n in seed_names},
              personalSaveAccessed=False,fixtureOnly=True))

    output = E / ('ShippingAcceptance/' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + identifier[:8])
    output.mkdir(parents=True)
    stop = LAB / 'Automation/stop-shipping-acceptance'
    assert not stop.exists(), 'Shipping acceptance stop requested'
    status = dict(task='MAIN-131-shipping-acceptance', candidate=str(root), output=str(output), fixture=str(fixture),
                  startedAt=datetime.datetime.now().astimezone().isoformat(), state='running', passed=False,
                  configuration='Shipping', executableSha256=sha(exe), noOSInput=True, personalSaveAccessed=False,
                  windowsSecuritySettingsChanged=False, phases=[])
    status['gpuGate'] = str(gate)
    status['scope'] = approval['scope']
    if repair_only or flight_only or visual237 or robot239: status['resolution']=repair_resolution
    status['gameplayBaselineEvidence'] = str(baseline) if baseline else None
    shutil.copy2(gate, output / 'gpu-preflight.json')
    write(output / 'status.json', status)
    gpu = GpuLoad(); gpu_samples = []
    process = None
    try:
        security_events(status['startedAt'], exe, output / 'security-preflight.json')
        for phase in ([30] if robot239 else [28,29] if visual237 else [26,27] if repair_only else [24,25] if interface_only else [21,23] if crew_only else [22] if engineer_only else [21] if player_only else range(19,21) if mine_only else [18] if cockpit_only else [17] if shadow_only else [16] if console_only else range(14,16) if medicine_only else range(12,14) if trade_only else range(10,12) if stellar_only else range(7,10) if resume259 else range(5,10) if presentation_only else range(10)):
            assert not stop.exists(), 'Stop requested before next phase'
            phase_snapshot = processes()
            require_no_authorization(phase_snapshot, output / f'phase-{phase}-authorization.json')
            assert not player_activity(phase_snapshot), 'User game appeared before next phase; defer acceptance'
            assert not any(n.startswith('wayfarercandidate') for n in phase_snapshot.values()), 'User player appeared between phases; do not interfere'
            args = [str(exe), '-WayfarerPackageAudit', '-WayfarerAuditId=' + identifier, '-WayfarerAuditPhase=' + str(phase),
                    '-UserDir=' + str(fixture / 'UserData'), '-RenderOffScreen', '-unattended', '-nosplash',
                    '-nosound', '-NoAudio', '-NoLoadingScreen', '-NoCrashDialog', '-NoEpicPortal', '-notraceserver',
                    '-windowed', '-ForceRes', '-ResX=' + str(repair_resolution[0] if repair_only or flight_only or visual237 or robot239 else 1280 if phase in (5,10,12,14,19) else 1920 if phase in (9,11,13,15,20,24,25) else 1600), '-ResY=' + str(repair_resolution[1] if repair_only or flight_only or visual237 or robot239 else 720 if phase in (5,10,12,14,19) else 1080 if phase in (9,11,13,15,20,24,25) else 900)]
            old_error_mode = kernel.SetErrorMode(0x0001 | 0x0002 | 0x8000)
            try:
                with (output / f'phase-{phase}-stdout.log').open('wb') as out, (output / f'phase-{phase}-stderr.log').open('wb') as err:
                    process = subprocess.Popen(args, cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                               creationflags=subprocess.CREATE_NO_WINDOW, shell=False)
            finally:
                kernel.SetErrorMode(old_error_mode)
            status.update(phase=phase, pid=process.pid); write(output / 'status.json', status)
            print(f'Shipping phase {phase}, owned PID {process.pid}, {output}', flush=True)
            assert normal_token(W.HANDLE(int(process._handle))), 'Unexpected elevated game token'
            started = time.monotonic(); observations = 0; last_gpu = started; busy_since = None
            while process.poll() is None:
                assert not stop.exists(), 'Stop requested for owned synthetic process'
                assert windows(process.pid) == 0, 'Unexpected native game window'
                snapshot = processes()
                assert not player_activity(snapshot, process.pid), 'User game appeared: stop only this audit and defer'
                require_no_authorization(snapshot, output / f'phase-{phase}-authorization.json', process.pid)
                sockets = endpoints(process.pid)
                assert not sockets, ('Unexpected game network endpoint', sockets)
                observations += 1
                now = time.monotonic()
                if now-last_gpu >= 1:
                    load = gpu.sample(process.pid); load.update(phase=phase,seconds=round(now-started,3),at=datetime.datetime.now().astimezone().isoformat()); gpu_samples.append(load); last_gpu=now
                    if load['externalBusyPercent']>40:
                        if busy_since is None: busy_since=now
                        assert now-busy_since<15, 'External GPU load returned for 15s; stop only owned test, do not accept contaminated run'
                    else: busy_since=None
                assert time.monotonic() - started < (480 if interface_only or repair_only or visual237 or robot239 else 720 if phase == 4 else 300 if stellar_only or trade_only or medicine_only or console_only or cockpit_only or player_only or engineer_only else 120), 'Fixed phase timeout'
                time.sleep(.05)
            elapsed = time.monotonic() - started
            code = process.returncode; process = None
            observed = dict(phase=phase, exitCode=code, passed=False, checks=0,
                            observationSamples=observations, seconds=round(elapsed, 2), elevated=False,
                            nativeWindows=0, networkEndpoints=0, consentProcesses=0)
            status['phases'].append(observed)
            write(output / 'status.json', status)
            security_events(status['startedAt'], exe, output / f'phase-{phase}-security.json')
            path = fixture / f'phase-{phase}.json'
            assert path.exists(), ('No runtime receipt', phase, code)
            shutil.copy2(path, output)
            result = read(path)
            observed.update(passed=result['passed'], checks=len(result['checks']))
            write(output / 'status.json', status)
            assert code == 0 and result['passed'], ('Runtime acceptance failed', phase)
            shot = fixture / ('robot-30-34.png' if robot239 else f'repair-{phase}-{20 if phase==26 else 1:02d}.png' if repair_only else f'ui-{phase}-{31 if phase==24 else 1:02d}.png' if interface_only else 'crew-reload-00.png' if crew_only and phase==23 else 'engineer-22-98.png' if engineer_r3 else 'engineer-22-17.png' if engineer_only else 'player-05.png' if player_only else f'phase-{phase}.png')
            assert shot.is_file() and shot.stat().st_size > 1024
            shutil.copy2(shot, output)
            if interface_only:
                metrics=result.get('presentationMetrics',{})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('actualSlateEvents') and not metrics.get('personalSaveAccessed')
                assert len(metrics['images'])==(plan226.get('interfaceViews',32) if phase==24 else 2)
                for index,item in enumerate(metrics['images']):
                    name=f'ui-{phase}-{index:02d}.png';assert item['file']==name
                    extra=fixture/name;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if repair_only:
                metrics=result.get('presentationMetrics',{})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('actualSlateEvents') and not metrics.get('personalSaveAccessed')
                assert metrics.get('processReload')==(phase==27)
                assert len(metrics['images'])==(21 if phase==26 else 2)
                for index,item in enumerate(metrics['images']):
                    name=f'repair-{phase}-{index:02d}.png';assert item['file']==name
                    extra=fixture/name;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if engineer_only:
                metrics=result.get('presentationMetrics',{})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('realPlayerViewport')
                assert not metrics.get('artInstalled') and not metrics.get('personalSaveAccessed')
                assert len(metrics['images'])==(99 if engineer_r3 else 18)
                for index,item in enumerate(metrics['images']):
                    name=f'engineer-22-{index:02d}.png';assert item['file']==name
                    extra=fixture/name;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if player_only and phase == 21:
                metrics = result.get('presentationMetrics', {})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('actualPlayerViewport')
                assert len(metrics['images']) == 6 and not metrics.get('personalSaveAccessed')
                for index, item in enumerate(metrics['images']):
                    name = f'player-{index:02d}.png'; assert item['file'] == name
                    extra = fixture / name; assert extra.is_file() and extra.stat().st_size > 1024
                    shutil.copy2(extra, output)
                assert metrics.get('crewImages') == ['crew-00.png','crew-01.png']
                for name in metrics['crewImages']:
                    extra=fixture/name; assert extra.is_file() and extra.stat().st_size>1024
                    shutil.copy2(extra,output)
                # Retain warning evidence; pixels still need review before release.
                assert not metrics.get('warnings'), ('Runtime screen warning remains', metrics['warnings'])
            if crew_only:
                metrics = result.get('presentationMetrics', {})
                flow = metrics.get('crewFlow', {}) if phase == 21 else metrics
                assert flow.get('passed') and flow.get('actualPackagedClient') and flow.get('normalVisualBinding')
                assert flow.get('processReload') == (phase == 23) and not flow.get('personalSaveAccessed')
                expected = ['crew-flow-00.png','crew-flow-01.png','crew-flow-02.png'] if phase == 21 else ['crew-reload-00.png']
                assert flow.get('images') == expected
                for name in expected:
                    extra=fixture/name;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if cockpit_only:
                metrics = result.get('presentationMetrics', {})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('realPlayerViewport')
                assert not metrics.get('artInstalled') and not metrics.get('personalSaveAccessed')
                assert len(metrics['interaction'])==2 and all(x['passed'] for x in metrics['interaction'])
                assert len(metrics['images'])==(82 if plan.get('candidateVariant') in ('cockpit-lod1','cockpit-lod2') else 40) and metrics['replacementCount']==38
                for index,item in enumerate(metrics['images']):
                    expected=f'cockpit-18-{index:02d}.png';assert item['file']==expected
                    extra=fixture/expected;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if console_only:
                metrics = result.get('presentationMetrics', {})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('realPlayerViewport')
                assert not metrics.get('artInstalled') and not metrics.get('personalSaveAccessed')
                if not shadow_only: assert len(metrics['interaction']) == 2 and all(x['passed'] for x in metrics['interaction'])
                assert len(metrics['images']) == ({'shadow1':10,'shadow2':16,'shadow3':6,'shadow4':10,'shadow5':14,'shadow6':8,'shadow7':8,'shadow8':20,'shadow9':30,'shadow10':16}[plan['candidateVariant']] if shadow_only else 34)
                for index, item in enumerate(metrics['images']):
                    expected = f'shadow-17-{index:02d}.png' if shadow_only else f'console-16-{index:02d}.png'
                    assert item['file'] == expected
                    extra = fixture / expected
                    assert extra.is_file() and extra.stat().st_size > 1024
                    shutil.copy2(extra, output)
            if trade_only or medicine_only or mine_only:
                metrics = result.get('presentationMetrics', {})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('actualSlateEvents')
                assert not metrics.get('personalSaveAccessed') and not metrics.get('humanHandlingVerified')
                images = metrics.get('images', [])
                assert len(images) == (8 if medicine_only or mine_only else 12), 'Missing fixed trade captures'
                for index, item in enumerate(images):
                    expected = f'mine-{phase}-{index:02d}.png' if mine_only else f'medicine-{phase}-{index:02d}.png' if medicine_only else f'trade-{phase}-{index:02d}.png'
                    assert item['file'] == expected
                    extra = fixture / expected
                    assert extra.is_file() and extra.stat().st_size > 1024
                    shutil.copy2(extra, output)
            if visual237:
                metrics=result.get('presentationMetrics',{})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and not metrics.get('personalSaveAccessed')
                assert len(metrics['images'])==(18 if phase==28 else 20)
                for index,item in enumerate(metrics['images']):
                    name=f"flight-{phase}-{index//2:02d}-{'on' if index%2 else 'off'}.png"
                    assert item['file']==name
                    extra=fixture/name;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if robot239:
                metrics=result.get('presentationMetrics',{})
                assert metrics.get('passed') and metrics.get('actualPackagedClient') and metrics.get('gpuFullCycles') and not metrics.get('personalSaveAccessed')
                assert len(metrics['images'])==35 and metrics['autoLODs']==3
                if robot245:assert metrics['cookedDuty243']['passed'] and len(metrics['cookedDuty243']['checks'])==32
                for index,item in enumerate(metrics['images']):
                    name=f'robot-30-{index:02d}.png';assert item['file']==name
                    extra=fixture/name;assert extra.is_file() and extra.stat().st_size>1024;shutil.copy2(extra,output)
            if stellar_only:
                metrics = result.get('presentationMetrics', {})
                assert metrics.get('passed') and metrics.get('actualPackagedClient')
                assert not metrics.get('personalSaveAccessed') and not metrics.get('humanHandlingVerified')
                images = metrics.get('images', [])
                assert len(images) == (10 if phase == 10 else 8), 'Missing fixed stellar captures'
                for index, item in enumerate(images):
                    expected = f'stellar-{phase}-{index:02d}.png'
                    assert item['file'] == expected
                    extra = fixture / expected
                    assert extra.is_file() and extra.stat().st_size > 1024
                    shutil.copy2(extra, output)
            if phase in (5, 9) and approval.get('requireBusinessViews'):
                images = result.get('presentationMetrics', {}).get('businessImages', [])
                assert len(images) == (12 if approval.get('requireGameplayIcons') else 4), 'Missing fixed business HUD views'
                for index, item in enumerate(images):
                    expected = f'business-{phase}-{index}.png'
                    assert item['file'] == expected
                    if approval.get('requireGameplayIcons'):
                        assert item['icons']['passed'] and item['icons']['assetCount'] == 17
                        assert item['icons']['missingMode'] == (index >= 9)
                        if index >= 9: assert item['icons']['visibleImages'] == 0
                    extra = fixture / expected
                    assert extra.is_file() and extra.stat().st_size > 1024
                    shutil.copy2(extra, output)
            if phase == 7:
                for index in range(30 if hangar_text else 18 if hangar_only else 15):
                    extra=fixture/f'signage-{index}.png'
                    assert extra.is_file() and extra.stat().st_size>1024
                    shutil.copy2(extra,output)
            if phase == 7 and hangar_text:
                optical = read(fixture / 'hangar-optical.json')
                assert len(optical['images']) == 36 and not optical['sourceMapModified']
                shutil.copy2(fixture / 'hangar-optical.json', output)
                for index in range(36):
                    shot = fixture / f'hangar-optical-{index:02d}.png'
                    assert shot.is_file() and shot.stat().st_size > 1024
                    shutil.copy2(shot, output)
            print(f'Shipping phase {phase} passed; {observations} socket/window/token observations', flush=True)
        status.update(state='completed', passed=True)
    except BaseException as error:
        status.update(state='failed', passed=False, error=str(error))
        raise
    finally:
        gpu.close(); write(output / 'gpu-load.json',dict(samples=gpu_samples,externalAbortPercent=40,externalAbortSeconds=15,noOtherProcessesAltered=True))
        if process is not None and process.poll() is None: process.kill(); process.wait()
        status.update(pid=None, endedAt=datetime.datetime.now().astimezone().isoformat())
        write(output / 'status.json', status)
        approval.update(consumed=True, evidence=str(output), endedAt=status['endedAt'])
        write(approval_path, approval)
    print(json.dumps({'passed':status['passed'], 'output':str(output)}), flush=True)


if __name__ == '__main__':
    run()
