"""One-time, content-preserving repair. Preview by default; --apply writes exact plan."""
import argparse
import collections
import difflib
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
from shared_markdown import atomic_write, crlf, insert_before

LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
OUT = LAB / 'Automation/Evidence/Docs432'
LOG = ROOT / 'Starship-Interior/docs/并行开发.md'
BOARD = LAB / 'Docs/ArtRequests.md'
AUTHOR = ROOT / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/source-material-p1/SHARED-LOG-BLOCK-MAIN430.md'
ANCHOR = '**2026-11-10 ART-WORLD-04 candidate-material-p1 '


def sha(b):
    return hashlib.sha256(b).hexdigest()


def lf(b):
    return crlf(b).replace(b'\r\n', b'\n')


def nonempty(b):
    return [s for s in lf(b).split(b'\n') if s.strip()]


def compact_new_block(lines):
    """Only uncommitted insertions: collapse inflated blank runs outside fences."""
    result = []; fenced = False; blanks = 0
    for line in lines:
        if line.lstrip().startswith((b'```', b'~~~')):
            fenced = not fenced
        if line.strip():
            blanks = 0; result.append(line)
        else:
            blanks += 1
            if fenced or blanks == 1:
                result.append(line)
    return b'\n'.join(result).strip(b'\n') + b'\n\n'


def restore_log(raw, head):
    """Keep HEAD line-for-line and splice every existing uncommitted content block."""
    old, current = lf(head).split(b'\n'), lf(raw).split(b'\n')
    oi = [i for i,s in enumerate(old) if s.strip()]
    ci = [i for i,s in enumerate(current) if s.strip()]
    matcher = difflib.SequenceMatcher(None, [old[i] for i in oi], [current[i] for i in ci], autojunk=False)
    inserts = []; records = []
    for tag,a,b,c,d in matcher.get_opcodes():
        if tag == 'equal':
            continue
        if tag != 'insert':
            raise ValueError('Substantive HEAD edit detected; requires manual merge: ' + str((tag,a,b,c,d)))
        block = compact_new_block(current[ci[c]:ci[d-1]+1])
        at = oi[a] if a < len(oi) else len(old)-1
        inserts.append((at, block))
        records.append(dict(nonemptyLines=d-c,first=current[ci[c]].decode('utf8'),last=current[ci[d-1]].decode('utf8')))
    for at,block in reversed(inserts):
        old[at:at] = block.decode('utf8').splitlines(keepends=False)
    fixed = b'\n'.join(x.encode('utf8') if isinstance(x,str) else x for x in old)
    if nonempty(fixed) != nonempty(raw):
        raise AssertionError('Repair changed or reordered content')
    ops = difflib.SequenceMatcher(None, lf(head).splitlines(), fixed.splitlines(), autojunk=False).get_opcodes()
    if any(tag not in ('equal','insert') for tag,*_ in ops):
        raise AssertionError('Repair must not change or delete any HEAD line')
    return crlf(fixed), records


def restore_board(raw, repaired_log):
    # The board is untracked. Shared consecutive lines reuse the repaired log's
    # exact spacing; other blank runs are compacted without touching text.
    lines = lf(repaired_log).split(b'\n'); ix = [i for i,l in enumerate(lines) if l.strip()]
    pairs = collections.defaultdict(set)
    for a,b in zip(ix,ix[1:]):
        pairs[(lines[a],lines[b])].add(b-a-1)
    src = lf(raw).split(b'\n'); si = [i for i,l in enumerate(src) if l.strip()]
    out = [src[si[0]]]; fenced = False
    for a,b in zip(si,si[1:]):
        if src[a].lstrip().startswith((b'```',b'~~~')):
            fenced = not fenced
        options = pairs.get((src[a],src[b]), set())
        if len(options) == 1:
            out.extend([b''] * next(iter(options)))
        else:
            out.extend(src[a+1:b] if fenced else ([b''] if b>a+1 else []))
        out.append(src[b])
    fixed = crlf(b'\n'.join(out) + b'\n')
    assert nonempty(fixed) == nonempty(raw)
    return fixed


def main(apply=False):
    OUT.mkdir(parents=True, exist_ok=True)
    checkpoint = OUT / 'repair.json'
    if checkpoint.exists():
        saved = json.loads(checkpoint.read_bytes())
        for p in (LOG,BOARD):
            assert p.read_bytes() == crlf(p.read_bytes())
        assert crlf(AUTHOR.read_bytes()).strip(b'\r\n') in LOG.read_bytes()
        print('Repair already applied; canonical endings and exact author block retained.'); return
    before = {str(p.relative_to(ROOT)):p.read_bytes() for p in (LOG,BOARD)}
    head_id = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
    head = subprocess.check_output(['git','show',head_id+':Starship-Interior/docs/并行开发.md'],cwd=ROOT)
    log, additions = restore_log(before[str(LOG.relative_to(ROOT))], head)
    board = restore_board(before[str(BOARD.relative_to(ROOT))], log)
    author = crlf(AUTHOR.read_bytes()).strip(b'\r\n') + b'\r\n\r\n'
    identity = author.split(b'\r\n')[0].decode('utf8')
    assert identity.encode() not in log and log.count(ANCHOR.encode()) == 1
    log_with_author = log.replace(ANCHOR.encode(), author + ANCHOR.encode(), 1)
    plan = dict(task='MAIN432-doc-repair',head=head_id,headSHA256=sha(head),
        semanticChangesBeforeRepair='Only five insertion blocks relative to HEAD; preserve all, including older uncommitted work.',
        existingInsertionBlocks=additions,headLinesModified=0,headLinesDeleted=0,
        contentPreservedBeforeAuthorInsertion=True,authorSource=str(AUTHOR),authorSourceSHA256=sha(AUTHOR.read_bytes()),
        authorCommit='55ad3d97',packageSHA256SUMS='99f29bbf59f46c183b8f2493d259d5f1aadd6706c512b0baf177b22bdbad6924',
        cause='MAIN429 ad-hoc writers at local 16:30 and 16:34 decoded raw CRLF bytes then used Path.write_text with Windows translation; repeated writes added CR. Later universal-newline reads expanded those CR into blank lines. 16:55 MAIN431 byte prepend preserved the existing malformed tail.',
        faultyOperation="text = path.read_bytes().decode('utf-8-sig'); path.write_text(text, 'utf8')",
        fixedWriter='Tools/Workflow/shared_markdown.py; current Tools/Sun431/record.py uses replace_section',files=[])
    targets = {str(LOG.relative_to(ROOT)):log_with_author,str(BOARD.relative_to(ROOT)):board}
    for rel,data in targets.items():
        raw=before[rel]
        plan['files'].append(dict(path=rel,beforeSHA256=sha(raw),afterSHA256=sha(data),beforeBytes=len(raw),afterBytes=len(data),
            beforeLF=raw.count(b'\n'),afterCRLF=data.count(b'\r\n'),canonical=data==crlf(data)))
    encoded=(json.dumps(plan,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    (OUT/'repair-plan.json').write_bytes(encoded)
    if not apply:
        print(json.dumps(plan['files'],ensure_ascii=False)); return
    # Small compressed recovery copies; never replace the worktree with HEAD.
    for rel,raw in before.items():
        (OUT/(Path(rel).stem+'.before.gz')).write_bytes(gzip.compress(raw,mtime=0))
        assert (ROOT/rel).read_bytes() == raw
    for rel,data in targets.items():
        atomic_write(ROOT/rel,data,expected=before[rel])
    # Real-file idempotence: repeated author insertion must be a byte no-op.
    actual = LOG.read_bytes()
    assert not insert_before(LOG, ANCHOR, AUTHOR.read_bytes(), identity=identity)
    assert LOG.read_bytes() == actual == log_with_author
    assert nonempty(actual.replace(author,b'',1)) == nonempty(before[str(LOG.relative_to(ROOT))])
    for rel,data in targets.items():
        assert (ROOT/rel).read_bytes() == data and b'\r' not in data.replace(b'\r\n',b'') and b'\n' not in data.replace(b'\r\n',b'')
    plan.update(applied=True,authorInsertedExactlyOnce=True,authorTextUnchanged=True,duplicateInsertByteNoOp=True)
    checkpoint.write_bytes((json.dumps(plan,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps(dict(applied=True,files=plan['files'],headLinesModified=0,headLinesDeleted=0,authorInsertedExactlyOnce=True),ensure_ascii=False))


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true')
    main(parser.parse_args().apply)
