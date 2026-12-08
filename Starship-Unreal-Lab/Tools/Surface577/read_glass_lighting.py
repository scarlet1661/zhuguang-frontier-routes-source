"""Read previously unexamined glass lighting/reflection flags; never save assets."""
import hashlib
import json
import os
from pathlib import Path

import unreal as u

L = Path(os.environ['WF577_LAB'])
H = L / 'Automation/Work/Release382Assets'
O = L / 'Automation/Evidence/Surface577/glass-lighting-native-r2'
assert Path(u.Paths.project_dir()).resolve() == H.resolve()
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert not (O / 'read.json').exists()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
asset = u.load_asset('/Game/Wayfarer/Materials/M_Glass_TwoSided')
assert isinstance(asset, u.Material)
rel = 'Content/Wayfarer/Materials/M_Glass_TwoSided.uasset'
assert sha(L / rel) == sha(H / rel)
properties = {}
for name in ('translucency_lighting_mode', 'screen_space_reflections',
             'two_sided', 'blend_mode', 'disable_depth_test'):
    value = asset.get_editor_property(name)
    properties[name] = value if isinstance(value, (bool, float, int, str)) else str(value)
result = dict(task='MAIN577', nativeExecuted=True, readOnly=True,
              properties=properties, sourceHashes={rel: sha(L / rel)},
              assetsSaved=False, gpuVerified=False,
              limitation='Material-level flags, not runtime component overrides or proof of visual benefit.')
(O / 'read.json').write_bytes((json.dumps(result, indent=2) + '\n').encode())
