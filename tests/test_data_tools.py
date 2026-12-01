# tests/test_data_tools.py

import os
import csv
import tempfile
import unittest

from modules.ai_core.data_tools import (
    DataTools,
    DataToolsError,
    MAX_PREVIEW_ROWS
)


class FakeRegistry(object):

    def __init__(self):
        self.tools = {}

    def register_tool(
        self,
        name,
        description,
        parameters,
        handler
    ):
        self.tools[name] = {
            "description": description,
            "parameters": parameters,
            "handler": handler
        }


class DataToolsTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.mkdtemp()

        self.csv_path = os.path.join(
            self.temp_dir,
            "mechanical.csv"
        )

        self._create_sample_csv()

        self.data_tools = DataTools({
            "mechanical": self.csv_path
        })

    def tearDown(self):

        try:
            os.remove(self.csv_path)
        except OSError:
            pass

        try:
            os.rmdir(self.temp_dir)
        except OSError:
            pass

    def _create_sample_csv(self):

        headers = [
            "Coil",
            "Grade",
            "YS",
            "UTS",
            "EL"
        ]

        rows = [
            ["100001", "ST12", "180", "300", "42"],
            ["100002", "ST14", "165", "290", "45"],
            ["100003", "DC01", "190", "320", "38"]
        ]

        with open(
            self.csv_path,
            "w",
            encoding="utf-8",
            newline=""
        ) as file_obj:

            writer = csv.writer(file_obj)

            writer.writerow(headers)

            for row in rows:
                writer.writerow(row)

    # --------------------------------------------------
    # Test 1
    # --------------------------------------------------

    def test_list_datasets(self):

        result = self.data_tools.list_datasets()

        self.assertEqual(result["count"], 1)

        self.assertEqual(
            result["datasets"][0]["dataset"],
            "mechanical"
        )

        self.assertTrue(
            result["datasets"][0]["available"]
        )

    # --------------------------------------------------
    # Test 2
    # --------------------------------------------------

    def test_get_data_overview(self):

        result = self.data_tools.get_data_overview(
            "mechanical"
        )

        self.assertEqual(result["row_count"], 3)

        self.assertEqual(result["column_count"], 5)

        self.assertEqual(
            result["columns"],
            ["Coil", "Grade", "YS", "UTS", "EL"]
        )

        self.assertGreater(
            result["file_size_bytes"],
            0
        )

    # --------------------------------------------------
    # Test 3
    # --------------------------------------------------

    def test_preview_dataset(self):

        result = self.data_tools.preview_dataset(
            "mechanical",
            limit=2
        )

        self.assertEqual(
            result["preview_count"],
            2
        )

        self.assertEqual(
            result["rows"][0]["Coil"],
            "100001"
        )

        self.assertEqual(
            result["rows"][0]["Grade"],
            "ST12"
        )

        self.assertEqual(
            result["rows"][0]["YS"],
            "180"
        )

    # --------------------------------------------------
    # Test 4
    # --------------------------------------------------

    def test_preview_limit_is_capped(self):

        result = self.data_tools.preview_dataset(
            "mechanical",
            limit=500
        )

        self.assertEqual(
            result["limit"],
            MAX_PREVIEW_ROWS
        )

        self.assertLessEqual(
            result["preview_count"],
            MAX_PREVIEW_ROWS
        )

    # --------------------------------------------------
    # Test 5
    # --------------------------------------------------

    def test_unknown_dataset_is_rejected(self):

        with self.assertRaises(DataToolsError):

            self.data_tools.get_data_overview(
                "secret_file"
            )

    # --------------------------------------------------
    # Test 6
    # --------------------------------------------------

    def test_only_configured_dataset_is_accessible(self):

        result = self.data_tools.list_datasets()

        dataset_ids = [
            item["dataset"]
            for item in result["datasets"]
        ]

        self.assertIn("mechanical", dataset_ids)

        self.assertNotIn(
            "another_file",
            dataset_ids
        )

    # --------------------------------------------------
    # Test 7
    # --------------------------------------------------

    def test_register_tools(self):

        registry = FakeRegistry()

        self.data_tools.register(registry)

        expected_tools = [
            "list_datasets",
            "get_data_overview",
            "preview_dataset"
        ]

        for tool_name in expected_tools:

            self.assertIn(
                tool_name,
                registry.tools
            )

            self.assertTrue(
                callable(
                    registry.tools[tool_name]["handler"]
                )
            )

    # --------------------------------------------------
    # Test 8
    # --------------------------------------------------

    def test_preview_headers_with_spaces(self):

        path = os.path.join(
            self.temp_dir,
            "spaces.csv"
        )

        with open(
            path,
            "w",
            encoding="utf-8",
            newline=""
        ) as file_obj:

            writer = csv.writer(file_obj)

            writer.writerow([" Coil ", " Grade "])

            writer.writerow(["100001", "ST12"])

        tools = DataTools({
            "spaces": path
        })

        result = tools.preview_dataset(
            "spaces",
            limit=1
        )

        self.assertEqual(
            result["columns"],
            ["Coil", "Grade"]
        )

        self.assertEqual(
            result["rows"][0]["Coil"],
            "100001"
        )

        os.remove(path)

    # --------------------------------------------------
    # Test 9
    # --------------------------------------------------

    def test_duplicate_headers_are_rejected(self):

        path = os.path.join(
            self.temp_dir,
            "duplicate.csv"
        )

        with open(
            path,
            "w",
            encoding="utf-8",
            newline=""
        ) as file_obj:

            writer = csv.writer(file_obj)

            writer.writerow(["YS", "YS"])

            writer.writerow(["180", "181"])

        tools = DataTools({
            "duplicate": path
        })

        with self.assertRaises(DataToolsError):

            tools.get_data_overview(
                "duplicate"
            )

        os.remove(path)


if __name__ == "__main__":
    unittest.main()