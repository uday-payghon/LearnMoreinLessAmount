import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import server


class StorageConfigurationTests(unittest.TestCase):
    def test_sqlite_remains_default_and_seeds_once(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "catalog.sqlite3"
            with patch.dict(os.environ, {}, clear=True), patch.object(server, "DB", database):
                server.init()
                server.init()

                public_data = server.data()
                admin_data = server.data(admin=True)

        self.assertEqual(len(public_data["courses"]), 0)
        self.assertEqual(len(admin_data["courses"]), len(server.SEED))
        self.assertEqual(set(public_data["settings"]), set(server.DEFAULT))

    def test_postgres_dsn_requires_tls_and_adds_connection_timeout(self):
        dsn = server.postgres_dsn(
            "postgresql://catalog@db.example.test/learning?sslmode=disable"
        )
        options = parse_qs(urlparse(dsn).query)

        self.assertEqual(options["sslmode"], ["require"])
        self.assertEqual(options["connect_timeout"], ["10"])

    def test_postgres_dsn_preserves_stronger_tls_and_existing_timeout(self):
        dsn = server.postgres_dsn(
            "postgres://catalog@db.example.test/learning"
            "?sslmode=verify-full&connect_timeout=5&application_name=catalog"
        )
        options = parse_qs(urlparse(dsn).query)

        self.assertEqual(options["sslmode"], ["verify-full"])
        self.assertEqual(options["connect_timeout"], ["5"])
        self.assertEqual(options["application_name"], ["catalog"])

    def test_postgres_dsn_allows_explicit_tls_disable_only_for_loopback(self):
        dsn = server.postgres_dsn(
            "postgresql://catalog@127.0.0.1/learning?sslmode=disable"
        )
        options = parse_qs(urlparse(dsn).query)

        self.assertEqual(options["sslmode"], ["disable"])

    def test_postgres_dsn_rejects_non_postgres_urls(self):
        with self.assertRaisesRegex(ValueError, "PostgreSQL connection URI"):
            server.postgres_dsn("https://db.example.test/learning")

    def test_placeholder_matches_selected_database(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(server.placeholder(), "?")

        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://catalog@db.example.test/learning"},
        ):
            self.assertEqual(server.placeholder(), "%s")


if __name__ == "__main__":
    unittest.main()
