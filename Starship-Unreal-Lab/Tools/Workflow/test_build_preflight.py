import contextlib
import io
import subprocess
import sys
import unittest
from unittest.mock import patch
import resource_budget as budget


class QuietBuildTests(unittest.TestCase):
    def test_inaccessible_trace_directory_fails_before_dotnet(self):
        for args in (['dotnet.exe','UnrealBuildTool.dll'], ['dotnet.exe','AutomationTool.dll','BuildCookRun','-build']):
            with self.subTest(args=args), patch('os.scandir',side_effect=PermissionError('trace directory denied')), patch.object(budget,'run_reserved') as launch, contextlib.redirect_stderr(io.StringIO()) as log:
                self.assertEqual(budget.run('build',args),1)
                self.assertIn('dotnet was not started',log.getvalue())
                launch.assert_not_called()

    def test_child_inherits_error_mode_and_caller_recovers_original(self):
        old=budget.K.GetErrorMode()
        def launch(*_):
            result=subprocess.check_output([sys.executable,'-c','import ctypes;print(ctypes.windll.kernel32.GetErrorMode())'],
                                            creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(int(result)&0x8003,0x8003)
            return 0
        with patch.object(budget,'run_reserved',launch):
            self.assertEqual(budget.run('build',[sys.executable]),0)
        self.assertEqual(budget.K.GetErrorMode(),old)


if __name__=='__main__':
    unittest.main()
