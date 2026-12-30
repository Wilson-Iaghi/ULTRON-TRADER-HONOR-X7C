import os
import tempfile
import unittest
from ultron.credentials import save_credentials, configured_status

class CredentialStoreTests(unittest.TestCase):
    def test_save_and_detect_without_returning_secret(self):
        with tempfile.TemporaryDirectory() as folder:
            os.chmod(folder, 0o700)
            result = save_credentials(folder, "gem-test-123", "or-test-456")
            self.assertEqual(result, {"gemini_configured": True, "openrouter_configured": True})
            self.assertEqual(configured_status(folder), result)
            path = os.path.join(folder, "providers.env")
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("GEMINI_API_KEY=gem-test-123", content)
            self.assertIn("OPENROUTER_API_KEY=or-test-456", content)
            self.assertNotIn("gem-test-123", str(result))
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)

    def test_blank_fields_preserve_existing_key(self):
        with tempfile.TemporaryDirectory() as folder:
            save_credentials(folder, "gem-test-123", "")
            result = save_credentials(folder, "", "or-test-456")
            self.assertEqual(result, {"gemini_configured": True, "openrouter_configured": True})

    def test_reject_newline_injection(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_credentials(folder, "valid\nOPENROUTER_API_KEY=bad", "")

if __name__ == "__main__":
    unittest.main()
