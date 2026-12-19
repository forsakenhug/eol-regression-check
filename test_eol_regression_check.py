"""Run the shipped CLI with text fixtures, retaining their actual bytes."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).with_name("eol_regression_check.py")


class CliTests(unittest.TestCase):
    def check(self, before, after, *args):
        with tempfile.TemporaryDirectory() as root:
            a, b = Path(root)/"before.txt", Path(root)/"after.txt"
            a.write_bytes(before)
            b.write_bytes(after)
            run = subprocess.run([sys.executable, str(CLI), str(a), str(b), *args], capture_output=True, text=True)
            self.assertEqual((a.read_bytes(),b.read_bytes()),(before,after))
            return run.returncode, json.loads(run.stdout) if run.stdout else None

    def test_catches_crlf_to_lf_after_one_edit(self):
        code, data = self.check(b"alpha\r\nbeta\r\n", b"alpha\nedited\n")
        self.assertEqual(code, 1)
        self.assertEqual(data["before"], {"CRLF":2})
        self.assertEqual(data["after"], {"LF":2})

    def test_accepts_edit_and_insertion_with_original_style(self):
        self.assertEqual(self.check(b"alpha\r\nbeta\r\n",b"alpha\r\nedited\r\nnew\r\n")[0],0)

    def test_mixed_unchanged_lines_can_move_before_failing(self):
        code, data = self.check(b"alpha\r\nbeta\nlast",b"inserted\nalpha\nbeta\nlast")
        self.assertEqual(code,1)
        self.assertEqual(data["examples"], [{"before_line":1,"after_line":2,"before":"CRLF","after":"LF"}])

    def test_duplicate_only_mixed_evidence_is_inconclusive(self):
        self.assertEqual(self.check(b"same\r\nsame\n",b"same\nsame\n")[0],2)

    def test_eof_change_is_explicitly_configurable(self):
        self.assertEqual(self.check(b"alpha\nbeta\n",b"alpha\nbeta")[0],1)
        self.assertEqual(self.check(b"alpha\nbeta\n",b"alpha\nbeta","--allow-eof-change")[0],0)

    def test_legacy_cr_and_utf8_bom(self):
        code,data=self.check(b"\xef\xbb\xbfalpha\rbeta\r",b"alpha\rupdated\r")
        self.assertEqual(code,0)
        self.assertEqual(data["before"],{"CR":2})

    def test_refuses_binary(self):
        self.assertEqual(self.check(b"alpha\0\r\n",b"beta\n"),(2,None))


if __name__ == "__main__":
    unittest.main()
