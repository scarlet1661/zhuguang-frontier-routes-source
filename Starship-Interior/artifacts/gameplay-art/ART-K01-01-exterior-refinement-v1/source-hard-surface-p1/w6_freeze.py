# ART-WORLD-06 (Claude, MAIN495): freeze helper shared by the packages. Builds <package>.building from an explicit {target: source} map,
# writes manifest.json, FILELIST.txt and SHA256SUMS.txt, verifies every sum, then renames. Refuses to overwrite.
import os, json, shutil, hashlib, time
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def guard_top(lab, accept):
    """the top MAIN section of ArtRequests must be one this task was read against (MAIN495 is the user's message; ArtRequests may still show MAIN494)"""
    req = open(os.path.join(lab, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); i0 = req.index('## MAIN'); top = req[i0:req.index('## MAIN', i0 + 1)]
    assert any(top.startswith(a) for a in accept), 'the top MAIN section changed: read it again\n' + top[:1200]; return top.split('\n', 1)[0]
def freeze(pkg, files, manifest, readme_src):
    assert not os.path.exists(pkg); bld = pkg + '.building'; assert not os.path.exists(bld)
    for dst, src in files.items():
        d = os.path.join(bld, *dst.split('/')); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(src, d)
    open(os.path.join(bld, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(readme_src, encoding='utf-8').read().replace('\r\n', '\n'))
    json.dump(manifest, open(os.path.join(bld, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    names = sorted(os.path.relpath(os.path.join(r, f), bld).replace(os.sep, '/') for r, _, fs in os.walk(bld) for f in fs)
    open(os.path.join(bld, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(bld, *f.split('/')))) for f in names))
    names = sorted(names + ['FILELIST.txt'])
    open(os.path.join(bld, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(bld, *f.split('/'))), f) for f in names))
    for line in open(os.path.join(bld, 'SHA256SUMS.txt'), encoding='utf-8'):
        h, f = line.rstrip('\n').split('  ', 1); assert sha(os.path.join(bld, *f.split('/'))) == h, f
    for k in range(10):
        try: os.rename(bld, pkg); break
        except PermissionError: time.sleep(2)
    else: raise RuntimeError('rename blocked')
    return sha(os.path.join(pkg, 'SHA256SUMS.txt')), len(names) + 1
