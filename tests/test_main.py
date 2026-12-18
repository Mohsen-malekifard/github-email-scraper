import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import main


class EmailValidationTests(unittest.TestCase):
    def test_accepts_plain_public_email(self):
        self.assertTrue(main.is_public_email("dev@example.com", False))

    def test_rejects_missing_or_malformed_email(self):
        self.assertFalse(main.is_public_email(None, False))
        self.assertFalse(main.is_public_email("not-an-email", False))
        self.assertFalse(main.is_public_email("two words@example.com", False))

    def test_excludes_noreply_by_default(self):
        self.assertFalse(
            main.is_public_email("123+dev@users.noreply.github.com", False)
        )
        self.assertTrue(
            main.is_public_email("123+dev@users.noreply.github.com", True)
        )


class OutputTests(unittest.TestCase):
    def test_writes_sorted_unique_email_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "emails.txt"
            main.write_emails(output, ["z@example.com", "a@example.com"])
            self.assertEqual(output.read_text(), "a@example.com\nz@example.com\n")


if __name__ == "__main__":
    unittest.main()
