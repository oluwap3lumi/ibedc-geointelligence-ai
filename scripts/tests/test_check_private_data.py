"""Known-path tests for the repository privacy guard."""

import unittest

from scripts.check_private_data import is_forbidden


class PrivateDataPathTests(unittest.TestCase):
    """Exercise case-insensitive private path detection without file contents."""

    def test_blocks_private_and_generated_paths(self) -> None:
        blocked = (
            "data/private/source.csv",
            "data/private/register.xlsx",
            "fixtures/REGISTER.XLSM",
            ".env",
            ".env.production",
            "apps/api/.env.local",
            "exports/report.pdf",
        )

        for path in blocked:
            with self.subTest(path=path):
                self.assertTrue(is_forbidden(path))

    def test_allows_public_configuration_and_synthetic_fixtures(self) -> None:
        allowed = (
            ".env.example",
            "apps/web/.env.example",
            "data/fixtures/synthetic.csv",
            "docs/data-dictionary.md",
        )

        for path in allowed:
            with self.subTest(path=path):
                self.assertFalse(is_forbidden(path))


if __name__ == "__main__":
    unittest.main()
