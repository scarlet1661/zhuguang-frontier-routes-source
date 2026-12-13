# ZG-K01-FIRSTHAUL-AQUIFER-09: compiles the real WFBerth::Batch / Metal::pad (copied at run time from the
# crossing75 fixture) together with glasshouse.inl, runs aquifer() once outside the engine against ue_stub.h and
# returns every triangle. Author-side only: local MSVC, a temporary directory that is removed afterwards,
# no engine, no editor, no client. struct OrbitPier is not compiled here: glasshouse.inl does not use it.
import os, re, shutil, subprocess, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..', '..', '..'))
FIXTURE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'K01FirstHaul', 'crossing75-fixture', 'selection', 'WayfarerHangarSigns.cpp')
VS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC'
KIT = r'C:\Program Files (x86)\Windows Kits\10'
MAIN = r'''
static void dump(const char* path, WFBerth::Metal& Set){
    FILE* f = nullptr; fopen_s(&f, path, "wb"); if(!f) return;
    for(int s = 0; s < WFBerth::Count; s++){
        const auto& B = Set.Sections[s];
        for(int i = 0; i + 2 < B.Face.Num(); i += 3){
            int32 head[2] = {0, s}; fwrite(head, 4, 2, f);
            for(int k = 0; k < 3; k++){ const FVector& P = B.Vertex[B.Face[i + k]]; double q[3] = {P.X, P.Y, P.Z}; fwrite(q, 8, 3, f); }
        }
    }
    fclose(f);
}
'''


def between(text, a, b):
    i = text.index(a); return text[i:text.index(b, i)]


def fixture():
    fx = open(FIXTURE, encoding='utf-8').read().replace('\r\n', '\n')
    if 'struct OrbitPier{' not in fx or 'aquifer' in fx:
        raise ValueError('fixture: struct OrbitPier missing, or aquifer already present')
    return fx


def sources():
    kit = between(fixture(), 'using V2=FVector2D;', '    UProceduralMeshComponent* mount(') + '};\n'
    return kit, open(os.path.join(OUT, 'glasshouse.inl'), encoding='utf-8').read()


def unit(kit, body, path):
    return ('#include "ue_stub.h"\nnamespace WFBerth {\n' + kit + body + '\n}\n' + MAIN +
            'int main(){\n    static WFBerth::Metal Set;\n    WFBerth::aquifer(Set);\n    dump("%s", Set);\n    return 0;\n}\n' % path.replace('\\', '/'))


def env():
    msvc = os.path.join(VS, sorted(os.listdir(VS))[-1]); inc = os.path.join(KIT, 'Include'); sdk = sorted(os.listdir(inc))[-1]
    e = dict(os.environ)
    e['INCLUDE'] = ';'.join([os.path.join(msvc, 'include')] + [os.path.join(inc, sdk, k) for k in ('ucrt', 'shared', 'um')])
    e['LIB'] = ';'.join([os.path.join(msvc, 'lib', 'x64')] + [os.path.join(KIT, 'Lib', sdk, k, 'x64') for k in ('ucrt', 'um')])
    return os.path.join(msvc, 'bin', 'Hostx64', 'x64', 'cl.exe'), e


def read(path):
    raw = open(path, 'rb').read(); n = len(raw) // 80
    rec = np.frombuffer(raw, dtype=np.dtype([('fn', '<i4'), ('slot', '<i4'), ('p', '<f8', (3, 3))]), count=n)
    return rec['slot'].copy(), rec['p'].copy()


def run():
    """-> {'tris': (slot, triangles), 'log': compiler text}"""
    kit, body = sources(); cl, e = env(); tmp = tempfile.mkdtemp(prefix='aquifer09-'); res = {'log': ''}
    try:
        shutil.copy(os.path.join(HERE, 'ue_stub.h'), tmp); binp = os.path.join(tmp, 'new.bin')
        with open(os.path.join(tmp, 'new.cpp'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(unit(kit, body, binp))
        p = subprocess.run([cl, '/nologo', '/std:c++20', '/EHsc', '/O1', '/W4', '/we4456', '/we4457', '/we4458', '/we4459', '/utf-8', '/bigobj',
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
    r = run(); print(r['log']); slot, p = r['tris']; print(len(p), 'triangles')
