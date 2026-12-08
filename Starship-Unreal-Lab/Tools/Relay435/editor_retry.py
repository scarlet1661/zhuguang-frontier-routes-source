"""Regenerate only the stale editor makefile; retain compiled objects and failed evidence."""
import shutil
from pathlib import Path
import editor

editor.OUT = editor.E / 'editor-r1'
original_hidden = editor.runner.hidden


def rebuild_makefile(args, host, env, label, out):
    assert label == 'compile' and out == editor.OUT
    prior = editor.read(editor.LAB / 'Automation/Evidence/Station434/editor-r1/build-status.json')
    host = Path(host).resolve()
    assert host == Path(prior['package']).resolve()
    editor.runner.idle(host)
    cache = host / 'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
    assert cache.resolve().is_relative_to(host) and cache.is_file() and not cache.is_symlink()
    backup = out / 'prior-Makefile.bin'
    assert not backup.exists()
    old_hash = editor.sha(cache)
    shutil.copy2(cache, backup)
    assert editor.sha(backup) == old_hash
    editor.write(out / 'makefile-invalidation.json', dict(
        path=str(cache), backup=str(backup), sha256=old_hash,
        reason='UE 5.8 BuildMode still loads the makefile with NoUBTMakefiles; the stale graph omitted two new source files.',
        scope='One generated Makefile.bin only; objects, action history and dependency caches retained.'))
    cache.unlink()
    success = False
    try:
        code = original_hidden(args, host, env, label, out)
        if code == 0:
            log = (out / 'compile.log').read_text('utf-8', errors='replace')
            assert 'WayfarerRelayProject.cpp' in log and 'WayfarerSessionRelay.cpp' in log
            assert cache.is_file()
            success = True
        return code
    finally:
        if not success:
            shutil.copy2(backup, cache)


if __name__ == '__main__':
    editor.runner.hidden = rebuild_makefile
    editor.build()
