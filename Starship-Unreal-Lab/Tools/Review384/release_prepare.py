"""Reuse the ordinary release flow, retaining its acceptance and save protections."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
for name in ('publish.py','desktop.ps1'):
    text=(HERE.parent/'Review382'/name).read_text('utf-8-sig')
    text=text.replace('382','384').replace('378','382')
    if name=='publish.py':
        text=text.replace('component-scoped diagnostic frame material','six component-scoped secured straps')
    (HERE/name).write_text(text,'utf-8')
