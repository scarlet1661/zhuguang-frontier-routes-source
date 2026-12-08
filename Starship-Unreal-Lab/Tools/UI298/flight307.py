"""Record the window-only approach replay in the ordinary Shipping client."""
import ctypes
import sys
import release

EVIDENCE=release.E/'Flight307/r2'
release.OUT=EVIDENCE/'normal'
release.DEST=release.LAB/'Builds/Wayfarer-Preview-307-r2'

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    mode,=sys.argv[1:]
    if mode=='build':release.build(307,desktop_candidate=False)
    elif mode in ('window-seat720','window-before720','window-chase720','yaw1080','flow'):
        release.smoke(mode)
    else:raise ValueError(mode)
