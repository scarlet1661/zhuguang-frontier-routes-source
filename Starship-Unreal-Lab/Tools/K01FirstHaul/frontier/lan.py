"""Private test build of the two-PC room. No user profile is a build input."""
import hashlib
from pathlib import Path
import ssl
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT=Path(__file__).resolve().parents[3]
LAUNCHER="双机联营.exe"
SOURCE=("room_entry.py","private_room.py")
SECTOR=("district_host.py","district.py","district_berths.py")
SECTOR_EXE="共享星域.exe"


def server_sources(district=False,*,relief=True,channel=True,arrivals=True,baton=True):
    common=SOURCE+(("quay_arrivals.py",) if arrivals else ())
    if not district:return common
    return (common+SECTOR+(("relief.py",) if relief else ())+
            (("district_channel.py",) if channel else ())+(("baton.py",) if baton else ()))

def _recorded_sources(server,district):
    # Keep historical handshake bytes unchanged. New builds always stage
    # the dependencies above, including the joint market in a private room.
    return server_sources(district, relief=(server/'relief.py').is_file(),
                          channel=(server/'district_channel.py').is_file(),
                          arrivals=(server/'quay_arrivals.py').is_file(),
                          baton=(server/'baton.py').is_file())

# Only the enumerated CPython standard modules the port uses. Never mirror
# site-packages, script directories, user paths, virtual environments or .pth.
LIB="""__future__ _collections_abc _colorize _compat_pickle _compression _opcode_metadata _py_abc _pydecimal
_sitebuiltins _strptime _threading_local _weakrefset abc argparse ast base64 bisect bz2 calendar codecs
collections/__init__ concurrent/__init__ concurrent/futures/__init__ concurrent/futures/_base
concurrent/futures/thread configparser contextlib contextvars copy copyreg ctypes/__init__ ctypes/_endian
ctypes/wintypes datetime decimal dis email/__init__ email/_encoded_words email/_header_value_parser
email/_parseaddr email/_policybase email/base64mime email/charset email/contentmanager email/encoders
email/errors email/feedparser email/generator email/header email/headerregistry email/iterators
email/message email/mime/__init__ email/mime/base email/parser email/policy email/quoprimime email/utils
encodings/__init__ encodings/aliases encodings/ascii encodings/big5 encodings/cp1250 encodings/cp1251
encodings/cp1252 encodings/cp1256 encodings/cp437 encodings/cp850 encodings/cp932 encodings/cp949
encodings/cp950 encodings/gb18030 encodings/gbk encodings/idna encodings/latin_1 encodings/mbcs
encodings/oem encodings/punycode encodings/utf_16 encodings/utf_16_be encodings/utf_16_le encodings/utf_32
encodings/utf_32_be encodings/utf_32_le encodings/utf_8 encodings/utf_8_sig enum fnmatch functools
genericpath gettext glob gzip hashlib heapq hmac html/__init__ html/entities http/__init__ http/client
http/cookiejar http/cookies http/server importlib/__init__ importlib/_bootstrap
importlib/_bootstrap_external importlib/util inspect io ipaddress json/__init__ json/decoder json/encoder
importlib/_abc importlib/machinery pkgutil runpy
json/scanner keyword linecache locale logging/__init__ lzma mimetypes ntpath nturl2path numbers opcode
operator os pathlib/__init__ pathlib/_abc pathlib/_local platform posixpath pprint queue quopri random
re/__init__ re/_casefix re/_compiler re/_constants re/_parser reprlib secrets selectors shutil signal
socket socketserver sqlite3/__init__ sqlite3/dbapi2 ssl stat string stringprep struct subprocess
sysconfig/__init__ tempfile textwrap threading token tokenize traceback types typing urllib/__init__
urllib/error urllib/parse urllib/request urllib/response uuid warnings weakref
zipimport""".split()
BINS="""python.exe python3.dll python313.dll vcruntime140.dll vcruntime140_1.dll LICENSE.txt
DLLs/_bz2.pyd DLLs/_ctypes.pyd DLLs/_decimal.pyd DLLs/_hashlib.pyd DLLs/_lzma.pyd
DLLs/_queue.pyd DLLs/_socket.pyd DLLs/_sqlite3.pyd DLLs/_ssl.pyd DLLs/_uuid.pyd
DLLs/libcrypto-3.dll DLLs/libssl-3.dll DLLs/libffi-8.dll DLLs/select.pyd DLLs/sqlite3.dll
DLLs/unicodedata.pyd DLLs/zlib1.dll""".split()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def runtime(target):
    if sys.version_info[:2]!=(3,13) or not ssl.HAS_PSK or sys.platform!='win32':
        raise RuntimeError('Use the Windows x64 CPython 3.13 toolchain')
    root=Path(sys.base_prefix).resolve()
    def clean(file):
        src=root/file
        if not src.is_file() or src.resolve()!=src or not src.is_relative_to(root):
            raise ValueError(file)
        return src.read_bytes()
    target.mkdir()
    for file in BINS:
        (target/Path(file).name).write_bytes(clean(file))
    with ZipFile(target/'python313.zip','x') as out:
        for module in LIB:
            name=module+'.py'
            out.writestr(ZipInfo(name),clean('Lib/'+name),compress_type=ZIP_DEFLATED)
    (target/'python313._pth').write_bytes(b'python313.zip\r\n.\r\n')

def signature(game,server):
    # Gameplay and authority must both match before the visitor plays.
    from frontier.twin import SERVER
    h=hashlib.sha256(game.encode('ascii'))
    selected=_recorded_sources(server,(server/'district_host.py').is_file())
    for name in (*selected,*(s+'.py' for s in SERVER)):
        h.update(name.encode('ascii'))
        h.update(bytes.fromhex(sha(server/name)))
    return h.hexdigest()

def profile_args(enabled):
    if not enabled:return []
    return ['/define:PROFILE416','/r:System.Drawing.dll','/r:System.Runtime.Serialization.dll',
            str(Path(__file__).with_name('Entry416.cs'))]

def assemble(pack,csc,game,*,district=False,profiles=False):
    base=pack/'Windows/server'
    resources=[]
    for file in server_sources(district):
        value=(ROOT/'Server'/file).read_bytes()
        compile(value,file,'exec')
        with (base/file).open('xb') as out:out.write(value)
        resources.append(base/file)
    build=base/'room-build.txt'
    with build.open('xb') as out:out.write(signature(game,base).encode('ascii'))
    resources.append(build)
    folder=base/'Python313'
    runtime(folder)
    resources.extend(folder.iterdir())
    exe=pack/LAUNCHER
    if exe.exists():raise FileExistsError(exe)
    subprocess.run([str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
        '/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/out:'+str(exe),
        str(Path(__file__).with_name('Harbour.cs')),*profile_args(profiles)],creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    resources.append(exe)
    if district:
        sector=pack/SECTOR_EXE
        if sector.exists():raise FileExistsError(sector)
        subprocess.run([str(csc),'/nologo','/target:winexe','/platform:x64','/optimize+','/codepage:65001',
            '/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/main:SectorWindow','/out:'+str(sector),
            str(Path(__file__).with_name('Harbour.cs')),str(Path(__file__).with_name('SectorWindow.cs')),*profile_args(profiles)],
            creationflags=subprocess.CREATE_NO_WINDOW,check=True)
        resources.append(sector)
    return {item.relative_to(pack).as_posix():sha(item) for item in resources}

def validate(pack,files,game,sources=ROOT/'Server'):
    base=pack/'Windows/server'
    assert files[LAUNCHER]==sha(pack/LAUNCHER)
    assert signature(game,base)==(base/'room-build.txt').read_text('ascii')
    district=SECTOR_EXE in files
    if district:assert files[SECTOR_EXE]==sha(pack/SECTOR_EXE)
    assert (base/'district_host.py').is_file()==district
    selected=_recorded_sources(sources,district)
    assert selected==_recorded_sources(base,district)
    for name in selected:
        assert sha(sources/name)==sha(base/name)==files['Windows/server/'+name]
    folder=base/'Python313'
    assert {f.name for f in folder.iterdir()}=={Path(f).name for f in BINS}|{'python313.zip','python313._pth'}
    with ZipFile(folder/'python313.zip') as bundle:
        assert bundle.namelist()==[n+'.py' for n in LIB]
        assert bundle.testzip() is None
    assert (folder/'python313._pth').read_text('ascii').splitlines()==['python313.zip','.']
