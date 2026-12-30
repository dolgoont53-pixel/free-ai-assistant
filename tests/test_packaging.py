"""Check the Windows file lists without downloading or compiling anything."""
import unittest

from local_assistant import desktop
from windows import build


class PackageTests(unittest.TestCase):
    def test_runtime_files(self):
        shared = set(build.COMMON)
        desktop_only = set(build.DESKTOP)
        self.assertTrue(shared.isdisjoint(desktop_only))
        self.assertIn("desktop.py", shared)
        self.assertIn("local_assistant/__init__.py", shared)
        self.assertIn("local_assistant/host.py", desktop_only)
        for name in shared | desktop_only:
            with self.subTest(name=name):
                self.assertTrue((build.ROOT / name).is_file())

    def test_interface_assets(self):
        for app, files in (
            (desktop.LiteApp, build.COMMON),
            (desktop.App, build.COMMON + build.DESKTOP),
        ):
            for url, (path, _) in app.files.items():
                with self.subTest(edition=app.__name__, url=url):
                    self.assertIn("local_assistant/" + path, files)
        self.assertFalse(any("/ui/desktop/" in name for name in build.COMMON))
