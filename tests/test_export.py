from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

from scripts.check_export import inspect_frames


def sample(pts=(0, 512, 1024)):
    return '#tb 0: 1/12288\n#dimensions 0: 720x960\n' + ''.join(
        f'0, {p}, {p}, 512, 1036800, 0x12345678\n' for p in pts)


class ExportTests(unittest.TestCase):
    def test_duration_comes_from_brief(self):
        result = inspect_frames(sample(), Fraction(24), Fraction('0.125'), '720x960')
        self.assertEqual((result['video_check'], result['frames']), ('pass', 3))

    def test_wrong_duration_and_dimensions(self):
        result = inspect_frames(sample(), Fraction(24), Fraction(15), '1080x1920')
        self.assertEqual(result['video_check'], 'fail')
        self.assertEqual(len(result['issues']), 2)

    def test_missing_duplicate_and_skipped_frames(self):
        for times in ((), (0, 512, 512), (0, 512, 1536)):
            with self.subTest(times=times), self.assertRaises(ValueError):
                inspect_frames(sample(times), Fraction(24), Fraction('0.125'), None)

    def test_wrong_fps(self):
        with self.assertRaises(ValueError):
            inspect_frames(sample(), Fraction(30), Fraction('0.1'), None)

    def test_missing_tool_does_not_pass(self):
        root = Path(__file__).resolve().parents[1]
        check = subprocess.run([sys.executable, str(root / 'scripts/check_export.py'), __file__,
                                '--fps', '24', '--seconds', '15', '--ffmpeg', str(root / 'no-ffmpeg-here')],
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 1)
        self.assertEqual(json.loads(check.stdout)['video_check'], 'not verified')
