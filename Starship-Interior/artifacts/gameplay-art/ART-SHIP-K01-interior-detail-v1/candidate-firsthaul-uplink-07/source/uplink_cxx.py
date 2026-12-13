# ZG-K01-FIRSTHAUL-UPLINK-07: compiles the real WFBerth::Batch / Metal::pad (copied at run time from the
# arcade69 fixture) together with (a) the current radiator + receivingBridge + relayCabin of that fixture and
# (b) relay_work.inl with receiver_rims.inl inserted the way dock_signals.py does it, runs both outside
# the engine against ue_stub.h and returns every triangle. Author-side only: local MSVC, a temporary
# directory that is removed afterwards, no engine, no editor, no client.
import os, re, shutil, subprocess, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..', '..', '..'))
FIXTURE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'K01FirstHaul', 'arcade69-fixture', 'selection', 'WayfarerHangarSigns.cpp')
RIMS = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Tools', 'K01FirstHaul', 'receiver_rims.inl')
ANCHOR = '        const V3 focus=Centre+D*248.;'
NAMES = ('radiator', 'receivingBridge', 'relayCabin')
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
    kit = between(fx, 'using V2=FVector2D;', '    UProceduralMeshComponent* mount(') + '};\n'
    old = between(fx, 'static void radiator(Metal& M){', '// In metres in the station\'s docking frame.')
    new = open(os.path.join(OUT, 'relay_work.inl'), encoding='utf-8').read()
    if new.count(ANCHOR) != 1 or old.count(ANCHOR) != 1:
        raise ValueError('focus anchor multiplicity %d / %d' % (new.count(ANCHOR), old.count(ANCHOR)))
    rims = open(RIMS, encoding='utf-8').read().replace('\r\n', '\n')
    new = new.replace(ANCHOR, rims + '\n' + ANCHOR)
    return kit, old, new


def unit(kit, body, path):
    return ('#include "ue_stub.h"\nnamespace WFBerth {\n' + kit + body + '\n}\n' + MAIN +
            'int main(){\n    static WFBerth::Metal Set[3];\n    WFBerth::radiator(Set[0]);WFBerth::receivingBridge(Set[1]);WFBerth::relayCabin(Set[2]);\n'
            '    dump("%s", Set, 3);\n    return 0;\n}\n' % path.replace('\\', '/'))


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
    """-> {'old': (fn, slot, tris), 'new': (...), 'log': compiler text}; raises if a unit fails to compile or run"""
    kit, old, new = sources(); cl, e = env(); tmp = tempfile.mkdtemp(prefix='uplink07-'); res = {'log': ''}
    try:
        shutil.copy(os.path.join(HERE, 'ue_stub.h'), tmp)
        for name, body in (('old', old), ('new', new)):
            binp = os.path.join(tmp, name + '.bin')
            with open(os.path.join(tmp, name + '.cpp'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(unit(kit, body, binp))
            p = subprocess.run([cl, '/nologo', '/std:c++20', '/EHsc', '/O1', '/W4', '/we4456', '/we4457', '/we4458', '/we4459', '/utf-8',
                                name + '.cpp', '/Fe:' + name + '.exe'], cwd=tmp, env=e, capture_output=True, text=True, errors='replace',
                               creationflags=0x08000000)
            log = (p.stdout + p.stderr).strip(); res['log'] += '[%s] %s\n' % (name, re.sub(r'\s+', ' ', log))
            if p.returncode:
                raise RuntimeError('compile %s failed:\n%s' % (name, log))
            q = subprocess.run([os.path.join(tmp, name + '.exe')], cwd=tmp, capture_output=True, creationflags=0x08000000)
            if q.returncode:
                raise RuntimeError('run %s failed %d' % (name, q.returncode))
            res[name] = read(binp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res


if __name__ == '__main__':
    r = run(); print(r['log'])
    for k in ('old', 'new'):
        fn, slot, p = r[k]
        print(k, {n: int((fn == i).sum()) for i, n in enumerate(NAMES)}, 'triangles')
