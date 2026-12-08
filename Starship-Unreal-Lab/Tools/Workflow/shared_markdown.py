"""Shared-log edits: one explicit CRLF encoding, optimistic guard, atomic replacement.

Never feed read_bytes().decode() to write_text() on Windows: text output
translates LF again, turning existing CRLF into CRCRLF.
"""
from pathlib import Path
import os
import re
import tempfile


def crlf(value):
    raw = value.encode('utf-8') if isinstance(value, str) else value
    raw.decode('utf-8-sig')  # Refuse damaged encoding, do not silently replace it.
    return re.sub(rb'\r+\n|\r', b'\n', raw).replace(b'\n', b'\r\n')


def atomic_write(path, data, *, expected):
    """Write canonical bytes only; refuse to overwrite a changed working copy."""
    path = Path(path)
    if data != crlf(data):
        raise ValueError('Shared Markdown must contain canonical CRLF only')
    if path.read_bytes() != expected:
        raise RuntimeError('Shared Markdown changed; reread and merge: ' + str(path))
    if data == expected:
        return False
    fd, name = tempfile.mkstemp(prefix=path.name + '.', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if path.read_bytes() != expected:
            raise RuntimeError('Shared Markdown changed before replacement: ' + str(path))
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)
    return True


def replace_section(path, start, end, text):
    path = Path(path)
    raw = path.read_bytes()
    if raw != crlf(raw):
        raise ValueError('Repair mixed or repeated CR line endings before editing ' + str(path))
    start, end = start.encode('utf-8'), end.encode('utf-8')
    if raw.count(start) != 1 or raw.count(end) != 1:
        raise ValueError('Section boundaries must be unique')
    a, b = raw.index(start), raw.index(end)
    if b <= a:
        raise ValueError('Reversed section boundaries')
    atomic_write(path, raw[:a] + crlf(text) + raw[b:], expected=raw)


def insert_before(path, marker, text, *, identity):
    path = Path(path)
    raw = path.read_bytes()
    if raw != crlf(raw):
        raise ValueError('Repair mixed or repeated CR line endings before inserting')
    block = crlf(text).strip(b'\r\n') + b'\r\n\r\n'
    key = identity.encode('utf-8')
    if key in raw:
        if raw.count(key) != 1 or block not in raw:
            raise ValueError('Existing entry differs; review instead of overwriting')
        return False
    anchor = marker.encode('utf-8')
    if raw.count(anchor) != 1:
        raise ValueError('Insertion anchor must be unique')
    at = raw.index(anchor)
    return atomic_write(path, raw[:at] + block + raw[at:], expected=raw)
