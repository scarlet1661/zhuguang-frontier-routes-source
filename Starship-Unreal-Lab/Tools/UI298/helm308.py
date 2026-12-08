"""First V from the pilot seat during forward approach and reverse docking."""
import ctypes
import sys
import release

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    revision,mode=sys.argv[1:]
    assert revision in ('before','final')
    release.OUT=release.E/'Helm308'/revision/'normal'
    release.DEST=release.LAB/f'Builds/Wayfarer-Preview-308-{revision}'
    if mode=='build':release.build(308,desktop_candidate=False)
    elif mode in ('switch720','switch1080','reverse720','reverse1080','flow'):
        release.smoke(mode)
    else:raise ValueError(mode)
