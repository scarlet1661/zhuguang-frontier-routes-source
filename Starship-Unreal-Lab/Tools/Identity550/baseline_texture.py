"""Preserve the old BC as an isolated native asset for an in-client A/B pair."""
import json,os
from pathlib import Path
import unreal as u
L=Path(os.environ['WF550_LAB']);E=L/'Automation/Evidence/Identity550'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
assert Path(u.Paths.project_dir()).resolve()==(L/'Automation/Work/Release382Assets').resolve()
src='/Game/Exterior417/Textures/T_K01StarboardHullFore_BC'
dst='/Game/Wayfarer/Identity550/Textures/T_K01StarboardHullFore_Before'
assert not u.EditorAssetLibrary.does_asset_exist(dst)
t=u.EditorAssetLibrary.duplicate_asset(src,dst);assert t and u.EditorAssetLibrary.save_loaded_asset(t,False)
assert t.srgb and t.blueprint_get_size_x()==1024 and t.blueprint_get_size_y()==1024
(E/'native/baseline.json').write_bytes(json.dumps(dict(passed=True,source=src,asset=dst,comparisonOnly=True)).encode())
