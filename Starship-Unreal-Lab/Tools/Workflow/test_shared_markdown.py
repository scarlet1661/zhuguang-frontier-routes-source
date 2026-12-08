"""Small regression suite for the actual Windows double-newline failure."""
import tempfile
import unittest
from pathlib import Path
from shared_markdown import atomic_write, crlf, insert_before, replace_section


class SharedMarkdownTests(unittest.TestCase):
    def test_old_writer_reproduces_cr_growth_and_blank_inflation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'sample.md'
            p.write_bytes(b'a\r\nb\r\n')
            for _ in range(2):
                p.write_text(p.read_bytes().decode(), encoding='utf-8', newline='\r\n')
            self.assertEqual(p.read_bytes(), b'a\r\r\r\nb\r\r\r\n')
            self.assertEqual(p.read_text(), 'a\n\n\nb\n\n\n')

    def test_encoding_is_idempotent_preserves_content_and_bom(self):
        raw = b'\xef\xbb\xbf# A\r\r\r\n\r\nB\nC\rD'
        fixed = crlf(raw)
        self.assertEqual(fixed, b'\xef\xbb\xbf# A\r\n\r\nB\r\nC\r\nD')
        for _ in range(10):
            self.assertEqual(crlf(fixed), fixed)

    def test_section_edits_preserve_other_bytes_and_do_not_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'log.md'
            tail = b'## MAIN430 old\r\n\r\n  - keep spaces  \r\n'
            p.write_bytes(b'## MAIN431 old\r\n\r\n' + tail)
            for _ in range(3):
                replace_section(p, '## MAIN431 ', '## MAIN430 ', '## MAIN431 new\n\n')
                self.assertTrue(p.read_bytes().endswith(tail))
            self.assertTrue(insert_before(p, '## MAIN430 ', '**author entry**\n\n- content\n', identity='**author entry**'))
            before = p.read_bytes()
            self.assertFalse(insert_before(p, '## MAIN430 ', '**author entry**\n\n- content\n', identity='**author entry**'))
            self.assertEqual(before, p.read_bytes())

    def test_changed_working_copy_or_malformed_output_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'log.md'; p.write_bytes(b'new concurrent entry\r\n')
            with self.assertRaises(RuntimeError):
                atomic_write(p, b'replacement\r\n', expected=b'old\r\n')
            with self.assertRaises(ValueError):
                atomic_write(p, b'bad\r\r\n', expected=p.read_bytes())
            self.assertEqual(p.read_bytes(), b'new concurrent entry\r\n')
            self.assertEqual(list(Path(d).iterdir()), [p])

    def test_repair_keeps_head_and_every_uncommitted_line(self):
        from repair_shared_newlines432 import restore_log, restore_board, nonempty
        head = b'# history\n\n- one  \n- two\n'
        raw = b'# new\r\r\n\r\r\nNew work\r\r\n\r\r\n# history\r\r\n' + b'\r\r\n'*7 + b'- one  \r\r\n' + b'\r\r\n'*3 + b'- two\r\r\n'
        fixed, entries = restore_log(raw, head)
        self.assertTrue(fixed.endswith(crlf(head)))
        self.assertEqual(nonempty(raw), nonempty(fixed))
        self.assertEqual(len(entries), 1)
        self.assertEqual(restore_board(raw, fixed), fixed)
        with self.assertRaises(ValueError):
            restore_log(raw.replace(b'- two', b'- modified'), head)


if __name__ == '__main__':
    unittest.main()
