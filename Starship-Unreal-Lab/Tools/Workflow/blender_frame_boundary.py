"""Blender preload. Park a background batch in place at a completed image."""
import os
import sys
from multiprocessing.connection import PipeConnection
from pathlib import Path

import bpy

def install():
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    try:
        from resource_budget import acceptance_pending
    finally:
        sys.path.pop(0)
    handle=int(os.environ.pop('WAYFARER_FRAME_PIPE'))
    os.set_handle_inheritable(handle,False)
    channel=PipeConnection(handle)

    @bpy.app.handlers.persistent
    def boundary(*_):
        if not acceptance_pending():
            return
        # Keep the interpreter, scene, output and animation position alive.
        # Waiting here consumes no inference or rendering time.
        try:
            channel.send_bytes(b'boundary')
            if channel.recv_bytes()!=b'resume':
                raise RuntimeError('Invalid response from render supervisor')
        except (OSError,EOFError,RuntimeError) as error:
            # Blender ordinarily logs handler exceptions and continues rendering.
            print(f'Wayfarer render supervisor disconnected: {error}',file=sys.stderr,flush=True)
            os._exit(1)

    # pre covers demand arriving between images; write covers animation frames,
    # complete also covers stills whose author saves the Render Result separately.
    for handlers in (bpy.app.handlers.render_pre,bpy.app.handlers.render_write,bpy.app.handlers.render_complete):
        handlers.append(boundary)

install()
