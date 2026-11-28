from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from scripts import audit_component_coverage


class DatabaseConnectionClosureTests(unittest.TestCase):
    def test_component_inventory_closes_read_only_database(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "inventory.sqlite"
            with closing(sqlite3.connect(path)) as setup:
                setup.execute("CREATE TABLE sample (value INTEGER)")

            connections: list[sqlite3.Connection] = []
            connect = sqlite3.connect

            def capture(*args, **kwargs):
                connection = connect(*args, **kwargs)
                connections.append(connection)
                return connection

            with patch.object(audit_component_coverage, "inventory", return_value={}), patch(
                "scripts.audit_component_coverage.sqlite3.connect", side_effect=capture
            ):
                self.assertEqual(
                    audit_component_coverage.inventory_database(path, Path("baseline.gz"), {}), {}
                )

            self.assertEqual(len(connections), 1)
            with self.assertRaises(sqlite3.ProgrammingError):
                connections[0].execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
