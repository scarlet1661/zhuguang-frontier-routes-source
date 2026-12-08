"""Append a bounded checkpoint inside MAIN441, preserving all other authors' bytes."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import atomic_write,crlf
def record(note):
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        raw=p.read_bytes();start=raw.index('## MAIN441 ·'.encode());end=raw.index('## MAIN440 ·'.encode(),start)
        if note.encode() in raw[start:end]:continue
        atomic_write(p,raw[:end]+crlf(note+'\n\n')+raw[end:],expected=raw)
if __name__=='__main__':record(sys.argv[1])
