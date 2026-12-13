# ZG-K01-FIRSTHAUL-LIGHTER-08: compiles the real WFBerth::Batch / Metal::pad (copied at run time from the
# crossing73 fixture) together with lighter.inl, runs portLighter for the four variants outside the engine against
# ue_stub.h and returns every triangle. Author-side only: local MSVC, a temporary directory that is removed
# afterwards, no engine, no editor, no client. struct OrbitPier is not compiled here: lighter.inl does not use it.
import os, re, shutil, subprocess, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..', '..', '..'))
FIXTURE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'K01FirstHaul', 'crossing73-fixture', 'selection', 'WayfarerHangarSigns.cpp')
VS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC'
KIT = r'C:\Program Files (x86)\Windows Kits\10'
MAIN = r'''
static void dump(const char* path, WFBerth::Metal* Set, int n){
    FILE* f = nullptr; fopen_s(&f, path, "wb"); if(!f) return;
    for(int fn = 0; fn < n; fn++) for(int s = 0; s < WFBerth::Count; s++){
        const auto& B = Set[fn].Sections[s];
        for(int i = 0; i + 2 < B.Face.Num(); i += 3){
            int32 head[2] = {fn, s}; fwrite(head, 4, 2, f);
            for(int k = 0; k < 3; k++){ const FVector& P = B.Vertex[B.Face[i + k]]; double q[3] = {P.X, P.Y, P.Z}; fwrite(q, 8, 3, f); }
        }
    }
    fclose(f);
}
'''


def between(text, a, b):
    i = text.index(a); return text[i:text.index(b, i)]


def sources():
    fx = open(FIXTURE, encoding='utf-8').read().replace('\r\n', '\n')
    if 'struct OrbitPier{' not in fx or 'portLighter' in fx:
        raise ValueError('fixture: struct OrbitPier missing, or portLighter already present')
    kit = between(fx, 'using V2=FVector2D;', '    UProceduralMeshComponent* mount(') + '};\n'
    return kit, open(os.path.join(OUT, 'lighter.inl'), encoding='utf-8').read()


def unit(kit, body, path):
    return ('#include "ue_stub.h"\nnamespace WFBerth {\n' + kit + body + '\n}\n' + MAIN +
            'int main(){\n    static WFBerth::Metal Set[4];\n    WFBerth::portLighter(Set[0],true,true);WFBerth::portLighter(Set[1],false,true);\n'
            '    WFBerth::portLighter(Set[2],true,false);WFBerth::portLighter(Set[3],false,false);\n'
            '    dump("%s", Set, 4);\n    return 0;\n}\n' % path.replace('\\', '/'))

def env():
    msvc = os.path.join(VS, sorted(os.listdir(VS))[-1]); inc = os.path.join(KIT, 'Include'); sdk = sorted(os.listdir(inc))[-1]
    e = dict(os.environ)
    e['INCLUDE'] = ';'.join([os.path.join(msvc, 'include')] + [os.path.join(inc, sdk, k) for k in ('ucrt', 'shared', 'um')])
    e['LIB'] = ';'.join([os.path.join(msvc, 'lib', 'x64')] + [os.path.join(KIT, 'Lib', sdk, k, 'x64') for k in ('ucrt', 'um')])
    return os.path.join(msvc, 'bin', 'Hostx64', 'x64', 'cl.exe'), e


def read(path):
    raw = open(path, 'rb').read(); n = len(raw) // 80
    rec = np.frombuffer(raw, dtype=np.dtype([('fn', '<i4'), ('slot', '<i4'), ('p', '<f8', (3, 3))]), count=n)
    return rec['fn'].copy(), rec['slot'].copy(), rec['p'].copy()


def run():
    """-> {'tris': (variant, slot, triangles), 'log': compiler text}; variants in the order of lighter_build.VARIANTS"""
    kit, body = sources(); cl, e = env(); tmp = tempfile.mkdtemp(prefix='lighter08-'); res = {'log': ''}
    try:
        shutil.copy(os.path.join(HERE, 'ue_stub.h'), tmp); binp = os.path.join(tmp, 'new.bin')
        with open(os.path.join(tmp, 'new.cpp'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(unit(kit, body, binp))
        p = subprocess.run([cl, '/nologo', '/std:c++20', '/EHsc', '/O1', '/W4', '/we4456', '/we4457', '/we4458', '/we4459', '/utf-8',
                            'new.cpp', '/Fe:new.exe'], cwd=tmp, env=e, capture_output=True, text=True, errors='replace', creationflags=0x08000000)
        log = (p.stdout + p.stderr).strip(); res['log'] = re.sub(r'\s+', ' ', log)
        if p.returncode:
            raise RuntimeError('compile failed:\n' + log)
        q = subprocess.run([os.path.join(tmp, 'new.exe')], cwd=tmp, capture_output=True, creationflags=0x08000000)
        if q.returncode:
            raise RuntimeError('run failed %d' % q.returncode)
        res['tris'] = read(binp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res


if __name__ == '__main__':
    r = run(); print(r['log']); fn, slot, p = r['tris']
    print({i: int((fn == i).sum()) for i in range(4)}, 'triangles per variant')