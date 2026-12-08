"""P10 fixed probe retry: initialize normal lazy visuals before inspecting them.

Original build, failed 720p evidence and probe remain untouched. Product overlay
is unchanged; only the isolated audit's startup sequence changes.
"""
import ctypes
import sys
sys.dont_write_bytecode = True
import capture

capture.E = capture.E / 'r2'
capture.PROBE = capture.H / 'visual-r2.inl'
ctypes.windll.kernel32.SetErrorMode(0x8003)
if sys.argv[1] == 'build':
    capture.build()
elif sys.argv[1] == 'capture':
    print(capture.capture(int(sys.argv[2])))
else:
    raise SystemExit('Use build or capture 720|1080')
