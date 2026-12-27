"""Service bench S100 for the 301 / 302 source, code only: three existing .cpp files, no new file, asset or header.

frontier/install.py, after look302:
    if gen>=303:
        from . import bench100
        bench100.install(change,read,unit)
"""
def install(change, read, unit, bench=True, prompt=True):
    if bench:
        gate = 'void AWayfarerCabinPresentation::InstallKestrelInteriorPacks('
        rack = '            ZGCartridge::mount(*this,Rack,BenchFinishes);\n'
        change('KestrelHelm.cpp', (gate, unit('bench100.inl') + gate),
               (rack, rack + '#if WF_BENCH_S100\n            ZGBench100::Mount(*this,BenchFinishes);\n#endif\n'))
    if prompt:
        # Emergency lighting kept the aim point of the panel this bench replaced, in front of the screwdriver.
        # Move it to the amber isolator, ask for a look at the dial itself, and let the operator stand before it.
        near = 'FVector3f::Distance(%sFeet,FVector3f(0,0,-9.2))%s.6f'; here = 'FVector3f::Distance(%sFeet,FVector3f(.55f,0,-9.f))%s.85f'
        aim = '        const FVector Delta=Point-Eye;const double Distance=Delta.Size();\n'
        change('Interaction.cpp',
               ('if(Id==TEXT("power")){Point=FVector(-942,0,160);', 'if(Id==TEXT("power")){Point=FVector(-945,76,202);'),
               (aim, '''        if(Id==TEXT("power")){
            // Only the isolator dial answers. The tools below it stay silent.
            if(Forward.X>=-.05||Eye.X<=Point.X+2.)return;
            const FVector Face=Eye+Forward*((Point.X-Eye.X)/Forward.X);
            if(FMath::Abs(Face.Y-Point.Y)>9.||FMath::Abs(Face.Z-Point.Z)>9.)return;
        }
''' + aim),
               (near % ('Game->', '<'), here % ('Game->', '<')))
        change('Gameplay.cpp', (near % ('', '<'), here % ('', '<')), (near % ('', '>='), here % ('', '>=')))


FILES = ('WayfarerKestrelHelm.cpp', 'WayfarerInteraction.cpp', 'WayfarerGameplay.cpp')


def patched(selection, folder, **kw):
    """The three files as they would be built, in memory. selection is read only; every anchor must match exactly once."""
    from pathlib import Path
    text = {}
    def read(n): return text[n] if n in text else (Path(selection) / n).read_bytes().decode('utf-8-sig').replace('\r\n', '\n')
    def change(name, *pairs):
        s = read('Wayfarer' + name)
        for a, b in pairs:
            if s.count(a) != 1: raise ValueError((name, s.count(a), a[:80]))
            s = s.replace(a, b)
        text['Wayfarer' + name] = s
    install(change, read, lambda n: (Path(folder) / n).read_text('utf-8-sig').strip() + '\n', **kw)
    return text


if __name__ == '__main__':
    import difflib, sys
    from pathlib import Path
    here = Path(__file__).resolve().parent; src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    if dst.resolve() == src.resolve() or (dst / 'WayfarerKestrelHelm.cpp').exists(): raise SystemExit('write to an empty folder, never over the source')
    dst.mkdir(parents=True, exist_ok=True)
    for name, s in patched(src, here).items():
        (dst / name).write_text(s, 'utf8', newline='\n'); old = (src / name).read_bytes().decode('utf-8-sig').replace('\r\n', '\n')
        d = [l for l in difflib.unified_diff(old.splitlines(), s.splitlines(), name, name, lineterm='', n=0) if l[:1] in '+-' and l[:3] not in ('+++', '---')]
        print(name, sum(l[0] == '+' for l in d), 'lines added', sum(l[0] == '-' for l in d), 'removed')
