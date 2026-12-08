"""Read-only release checks; never execute the game or alter Windows security."""
import ctypes
import hashlib
import json
import xml.etree.ElementTree as ET
from ctypes import wintypes
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
EVIDENCE = LAB / 'Automation/Evidence'
read = lambda path: json.loads(path.read_text(encoding='utf-8-sig'))
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(path):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LoadLibraryExW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD]
    kernel.LoadLibraryExW.restype = wintypes.HMODULE
    kernel.FindResourceW.argtypes = [wintypes.HMODULE, ctypes.c_void_p, ctypes.c_void_p]
    kernel.FindResourceW.restype = wintypes.HANDLE
    kernel.SizeofResource.argtypes = [wintypes.HMODULE, wintypes.HANDLE]
    kernel.SizeofResource.restype = wintypes.DWORD
    kernel.LoadResource.argtypes = [wintypes.HMODULE, wintypes.HANDLE]
    kernel.LoadResource.restype = wintypes.HANDLE
    kernel.LockResource.argtypes = [wintypes.HANDLE]
    kernel.LockResource.restype = ctypes.c_void_p
    kernel.FreeLibrary.argtypes = [wintypes.HMODULE]
    # DATAFILE | IMAGE_RESOURCE maps data only: no executable entry point runs.
    module = kernel.LoadLibraryExW(str(path), None, 0x22)
    assert module, 'Cannot read PE resources'
    try:
        resource = kernel.FindResourceW(module, 1, 24)
        assert resource, 'Executable manifest missing'
        size = kernel.SizeofResource(module, resource)
        assert 0 < size < 1024 * 1024
        pointer = kernel.LockResource(kernel.LoadResource(module, resource))
        assert pointer
        root = ET.fromstring(ctypes.string_at(pointer, size))
        level = root.find('.//{*}requestedExecutionLevel')
        assert level is not None and level.attrib == {'level': 'asInvoker', 'uiAccess': 'false'}
        return level.attrib
    finally:
        kernel.FreeLibrary(module)


def verify():
    package = read(EVIDENCE / 'runtime-package-verification.json')
    assert package['passed'] and package['configuration'] == 'Shipping'
    candidate = Path(package['candidate']).resolve()
    assert candidate.is_relative_to(LAB / 'Builds')
    for name, expected in package['fileHashes'].items():
        assert sha(candidate / name) == expected, name
    host = Path(package['host'])
    receipt = read(host / 'Binaries/Win64/WayfarerCandidate-Win64-Shipping.target')
    assert receipt['Configuration'] == 'Shipping' and receipt['Platform'] == 'Win64'
    plugins = {p['Name']: p['Enabled'] for p in read(host / 'WayfarerCandidate.uproject')['Plugins']}
    for name in ('UdpMessaging', 'TcpMessaging', 'TraceUtilities', 'PythonScriptPlugin', 'EditorScriptingUtilities'):
        assert plugins[name] is False, name
    inner = candidate / 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate-Win64-Shipping.exe'
    manifests = {str(p.relative_to(candidate)): manifest(p) for p in (candidate / 'WayfarerCandidate.exe', inner)}
    binary = inner.read_bytes()
    forbidden = ('Control listening on port', 'Trace.Send', 'ToggleChannels', 'UdpMessaging', 'TcpMessaging')
    assert all(s.encode() not in binary and s.encode('utf-16-le') not in binary for s in forbidden)
    baseline = read(EVIDENCE / 'runtime-package-verification-20261023-195302-20977908.json')
    old = Path(baseline['candidate']) / 'WayfarerCandidate/Binaries/Win64/WayfarerCandidate.exe'
    assert sha(old) == baseline['fileHashes'][str(old.relative_to(Path(baseline['candidate']))).replace('\\', '/')]
    assert b'Control listening on port' in old.read_bytes(), 'Positive control missing'
    result = dict(passed=True, configuration='Shipping', candidate=str(candidate), executable=str(inner),
                  manifests=manifests, fileHashesVerified=len(package['fileHashes']),
                  traceListenerPresentInOldDevelopmentBinary=True, traceListenerMarkersAbsent=True,
                  networkMessagingPluginsDisabled=True, editorBackgroundBridgeChanged=False,
                  windowsSecuritySettingsChanged=False, executableLaunched=False,
                  runtimePromptAbsenceVerified=False, personalSaveAccessed=False,
                  limitation='Static cause removal verified; this Shipping binary has not been launched. Development gameplay/HUD acceptance remains separate.')
    (EVIDENCE / 'player-package-verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    verify()
