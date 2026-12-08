"""Publish the editable cockpit after building the reviewed hatch-side wall grip."""
from pathlib import Path
import hashlib
import json
import sys

import bpy

folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from r10_entry_handhold import build

source=Path(bpy.data.filepath)
evidence=folder.parents[2]/'Automation/Evidence/K01HelmIntegration'
if source.resolve()!=evidence/'fit/K01-flightdeck-craft-r9.blend':
    raise ValueError('Open the finished R9 source before assembling R10')
with source.open('rb') as handle:origin=hashlib.file_digest(handle,'sha256').hexdigest()
if origin!='cc1867719b40da57757bc7796f9a7101821f4a4b6ee0d3e433039db262ef6fb2':
    raise ValueError('R9 editable model changed')
new=build()
expected=json.loads((evidence/'craft-r10/entry-grab-check.json').read_bytes())
if set(x.name for x in new.objects)!=set(expected['objects']):
    raise ValueError('Replacement group differs from the inspected original')
target=evidence/'fit/K01-flightdeck-craft-r10.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
with target.open('rb') as handle:sha=hashlib.file_digest(handle,'sha256').hexdigest()
receipt=dict(source=str(target),sha256=sha,baseSource=str(source),baseSourceSHA256=origin,
             collections=[new.name],objects=expected['objects'],retire=[expected['originalActor']])
(evidence/'craft-r10/assembly.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
