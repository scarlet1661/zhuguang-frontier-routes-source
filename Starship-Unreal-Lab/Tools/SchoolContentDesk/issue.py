"""Publish a new versioned brief with the editorial direction included in the MCP read result."""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
QUEUE = HERE.parents[2] / "交付包/学校Claude-内容工单/工单"


def manuscript_status(desk=QUEUE.parent):
    """Read the version directory names and timestamps, without opening manuscripts."""
    titles = {}
    for manuscript in (desk/'自由稿').glob('稿-*/原文.md'):
        match = re.fullmatch(r'稿-(.+)--([a-f0-9]{64})', manuscript.parent.name)
        if match:
            title, fingerprint = match.groups()
            stamp = manuscript.parent.stat().st_mtime_ns
            titles.setdefault(title, []).append((stamp, fingerprint))
    return [dict(title=title, versions=len(versions), sha256=max(versions)[1])
            for title, versions in sorted(titles.items())]


def desk_status(queue=QUEUE):
    """Mirror the desktop extension's revision paths. Read receipt headers only."""
    desk = queue.parent
    rows = []
    for brief in sorted(p for p in queue.iterdir() if p.suffix == '.json' and p.is_file()):
        revision = hashlib.sha256(brief.read_bytes()).hexdigest()
        stem = f'{brief.stem}.{revision}'
        final = desk / '待审' / stem / '文稿.json'
        draft = desk / '草稿' / (stem + '.json')
        review = desk / '审稿' / brief.name
        state = '已存草稿' if draft.is_file() else '待交稿'
        row = {'id': brief.stem}
        if final.is_file():
            # The extension writes contentSha256 before the entries array.
            with final.open(encoding='utf-8-sig') as stream:
                for line in stream:
                    match = re.match(r'\s*"contentSha256"\s*:\s*"([0-9a-f]{64})"', line)
                    if match:
                        row['sha256'] = match[1]
                        break
                    if '"entries"' in line:
                        break
            if 'sha256' not in row:
                raise ValueError(f'交稿回执缺少指纹: {final}')
            reviewed = json.loads(review.read_text(encoding='utf-8-sig')) if review.is_file() else {}
            same_submission = (reviewed.get('contentSha256') == row['sha256']
                               and reviewed.get('revision') == revision)
            state = '已审' if same_submission else '新回件待审'
        rows.append({**row, 'status': state})
    return rows

def issue(source):
    brief = json.loads(source.read_text(encoding="utf-8-sig"))
    order_id = brief["id"]
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,63}", order_id):
        raise ValueError("Invalid content order ID")
    brief["editorialDirection"] = (HERE / "写作指导.md").read_text(encoding="utf-8").strip()
    target = QUEUE / (order_id + ".json")
    data = (json.dumps(brief, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if target.is_file() and target.read_bytes() == data:
        return target
    # Publish a fully written file; Windows rename refuses to replace an existing order.
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile(dir=QUEUE, suffix=".pending", delete=False) as tmp:
        temp = Path(tmp.name)
        tmp.write(data)
    try:
        temp.rename(target)
    finally:
        temp.unlink(missing_ok=True)
    return target

if __name__ == "__main__":
    if sys.argv[1:] == ['status']:
        print(json.dumps(desk_status(), ensure_ascii=False))
    else:
        print(issue(Path(sys.argv[1])))

