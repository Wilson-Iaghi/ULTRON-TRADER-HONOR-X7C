import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SideBySidePackageTests(unittest.TestCase):
    def test_lab_identity_differs_from_installed_trader(self):
        spec = (ROOT / "buildozer.spec").read_text(encoding="utf-8")
        self.assertIn("title = ULTRON LAB", spec)
        self.assertIn("package.name = ultronlab", spec)
        self.assertIn("package.domain = org.ultron.honorx7c", spec)
        self.assertIn("version = 1.4.8", spec)

    def test_foreground_service_uses_installed_package(self):
        main = (ROOT / "main.py").read_text(encoding="utf-8")
        self.assertEqual(
            main.count('activity.getPackageName() + ".ServiceUltron"'), 2)
        self.assertNotIn(
            "org.ultron.honorx7c.ultrontrader.ServiceUltron", main)


if __name__ == "__main__":
    unittest.main()
