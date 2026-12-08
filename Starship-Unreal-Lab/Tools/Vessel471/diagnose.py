"""Recover symbols from the exact retained objects; never run the resulting binary."""
import ctypes,json,re,struct,subprocess,sys,os
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel471/compare'
H=Path(json.loads((L/'Automation/Evidence/World279-20261101/plan.json').read_bytes())['host'])
O=E/'diagnostic';O.mkdir(exist_ok=True)
sys.path.insert(0,str(L/'Tools'))
from Workflow.resource_budget import reserve
def section(p):
    b=p.read_bytes();pe=struct.unpack_from('<I',b,60)[0];n=struct.unpack_from('<H',b,pe+6)[0];opt=struct.unpack_from('<H',b,pe+20)[0]
    for i in range(n):
        q=pe+24+opt+i*40
        if b[q:q+8].rstrip(b'\0')==b'.text':
            size,off=struct.unpack_from('<II',b,q+16);return b[off:off+size]
    raise ValueError('No code section')
rsp=H/'Intermediate/Build/Win64/x64/WayfarerCandidate/Shipping/WayfarerCandidate-Win64-Shipping.exe.rsp'
raw=rsp.read_text('utf-8-sig')
for flag,name in [('OUT','WayfarerCandidate-Win64-Shipping.exe'),('PDB','WayfarerCandidate-Win64-Shipping.pdb')]:
    raw,n=re.subn(r'/'+flag+r':"[^"]+"',lambda m:f'/{flag}:"{O/name}"',raw);assert n==1
raw=raw.replace('/errorReport:prompt','/errorReport:none')+f'\n/MAP:"{O/"symbols.map"}"\n'
response=O/'symbols.rsp';response.write_text(raw,'utf-16')
link=Path('C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207/bin/Hostx64/x64/link.exe')
ctypes.windll.kernel32.SetErrorMode(0x8003)
if not (O/'symbols.map').exists():
    env=os.environ.copy();env['PATH']='C:/Program Files (x86)/Windows Kits/10/bin/10.0.22621.0/x64;'+env['PATH']
    with reserve('build',timeout=60,three_action_compile=True), (O/'link-sdk.log').open('wb') as log:
        r=subprocess.run([str(link),'@'+str(response)],cwd='C:/Program Files/Epic Games/UE_5.8/Engine/Source',creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,env=env)
        assert r.returncode==0
assert section(O/'WayfarerCandidate-Win64-Shipping.exe')==section(E/'shipping/WayfarerCandidate-Win64-Shipping.exe'),'Objects changed; cannot use symbols for crash'
rows=[]
for line in (O/'symbols.map').read_text(errors='replace').splitlines():
    m=re.match(r'\s+[0-9A-Fa-f]+:[0-9A-Fa-f]+\s+(\S+)\s+([0-9A-Fa-f]{16})\s',line)
    if m:rows.append((int(m[2],16),m[1]))
rows.sort()
base=0x140000000
rv=[0x143c975,0x14425f4,0x14410ee,0x6bfee8c,0x6e328f6,0x6e8ed61,0x6da6d99,0x259d2ea,0x258a17b,0x30e8a4c]
out=[]
for a in rv:
    v=next(v for v in reversed(rows) if v[0]<=base+a);out.append(dict(rva=hex(a),symbol=v[1],offset=base+a-v[0]))
(O/'crash-symbols.json').write_text(json.dumps(out,indent=2),'utf8');print(json.dumps(out,indent=2))
