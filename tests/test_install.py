from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from install import SKILL_FILES


ROOT = Path(__file__).resolve().parents[1]
DESTINATIONS = {
    "codex": ".agents/skills",
    "claude": ".claude/skills",
    "cursor": ".cursor/skills",
    "copilot": ".github/skills",
    "gemini": ".gemini/skills",
    "windsurf": ".windsurf/skills",
    "cline": ".cline/skills",
    "opencode": ".opencode/skills",
}


def cli(script, *args):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)


class InstallTests(unittest.TestCase):
    def assert_installed(self, destination):
        self.assertEqual({p.relative_to(destination).as_posix() for p in destination.rglob("*") if p.is_file()},
                         set(SKILL_FILES))
        for name in SKILL_FILES:
            installed = destination / name
            self.assertEqual(installed.read_bytes(), (ROOT / name).read_bytes())
            if installed.suffix == ".md":
                for link in re.findall(r"\]\(([^():\s#]+)(?:#[^)]*)?\)", installed.read_text(encoding="utf-8")):
                    target = (installed.parent / link).resolve()
                    self.assertIn(destination.resolve(), target.parents)
                    self.assertTrue(target.is_file(), f"{name}: missing {link}")

    def test_eight_mapped_targets_copy_full_package(self):
        with TemporaryDirectory() as directory:
            for agent, base in DESTINATIONS.items():
                with self.subTest(agent=agent):
                    project = Path(directory) / agent
                    result = cli(ROOT / "install.py", "--agent", agent, "--project", project)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assert_installed(project / base / "rugui-content")

    def test_custom_destination_and_installed_checker(self):
        with TemporaryDirectory() as directory:
            destination = Path(directory) / "custom"
            result = cli(ROOT / "install.py", "--skills-dir", destination)
            self.assertEqual(result.returncode, 0, result.stderr)
            installed = destination / "rugui-content"
            self.assert_installed(installed)
            result = cli(installed / "scripts/validate_plan.py", ROOT / "examples/selected-concept.json",
                         "--stage", "storyboard")
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_reinstall_does_not_overwrite(self):
        with TemporaryDirectory() as directory:
            destination = Path(directory) / "rugui-content"
            destination.mkdir()
            marker = destination / "SKILL.md"
            marker.write_text("Do not clobber", encoding="utf-8")
            result = cli(ROOT / "install.py", "--skills-dir", directory)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(marker.read_text(encoding="utf-8"), "Do not clobber")
            self.assertEqual(list(destination.iterdir()), [marker])

    def test_incomplete_source_refused_before_creating_destination(self):
        with TemporaryDirectory() as directory:
            base = Path(directory)
            installer = base / "install.py"
            shutil.copy2(ROOT / "install.py", installer)
            destination = base / "custom"
            result = cli(installer, "--skills-dir", destination)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Incomplete source package", result.stderr)
            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
