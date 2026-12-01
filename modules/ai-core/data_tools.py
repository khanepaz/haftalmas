# modules/ai_core/data_tools.py

import os
import csv
import codecs


MAX_PREVIEW_ROWS = 100
DEFAULT_PREVIEW_ROWS = 10


class DataToolsError(Exception):
    """Raised when a dataset operation fails."""
    pass


class DataTools(object):

    def __init__(self, datasets):
        """
        datasets example:
        {
            "mechanical": "C:/data/mechanical.csv",
            "chemistry": "C:/data/chemistry.csv"
        }
        """
        if not isinstance(datasets, dict):
            raise DataToolsError("Datasets must be a dictionary.")

        self.datasets = {}

        for dataset_id, path in datasets.items():

            if not isinstance(dataset_id, str):
                raise DataToolsError(
                    "Dataset ID must be a string."
                )

            if not dataset_id.strip():
                raise DataToolsError(
                    "Dataset ID cannot be empty."
                )

            if not isinstance(path, str):
                raise DataToolsError(
                    "Dataset path must be a string."
                )

            absolute_path = os.path.abspath(path)

            if not absolute_path.lower().endswith(".csv"):
                raise DataToolsError(
                    "Only CSV files are supported."
                )

            self.datasets[dataset_id] = absolute_path

    # --------------------------------------------------
    # Internal methods
    # --------------------------------------------------

    def _get_dataset_path(self, dataset_id):

        if dataset_id not in self.datasets:
            raise DataToolsError(
                "Unknown dataset: {}".format(dataset_id)
            )

        path = self.datasets[dataset_id]

        if not os.path.isfile(path):
            raise DataToolsError(
                "Dataset file not found."
            )

        return path

    def _get_encoding(self, path):

        with open(path, "rb") as file_obj:
            sample = file_obj.read(4096)

        if sample.startswith(codecs.BOM_UTF8):
            return "utf-8-sig"

        try:
            sample.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            return "cp1256"

    def _open_csv(self, path):

        encoding = self._get_encoding(path)

        try:
            file_obj = open(
                path,
                "r",
                encoding=encoding,
                newline=""
            )

            return file_obj

        except Exception as exc:
            raise DataToolsError(
                "Could not open CSV: {}".format(str(exc))
            )

    def _get_headers(self, reader):

        raw_headers = reader.fieldnames

        if not raw_headers:
            raise DataToolsError(
                "CSV file has no header row."
            )

        cleaned = []

        for header in raw_headers:

            if header is None:
                header = ""

            header = header.strip()

            if not header:
                raise DataToolsError(
                    "CSV contains an empty column name."
                )

            cleaned.append(header)

        if len(set(cleaned)) != len(cleaned):
            raise DataToolsError(
                "CSV contains duplicate column names."
            )

        return cleaned

    # --------------------------------------------------
    # Tool 1: List datasets
    # --------------------------------------------------

    def list_datasets(self):

        result = []

        for dataset_id, path in self.datasets.items():

            exists = os.path.isfile(path)

            item = {
                "dataset": dataset_id,
                "file_name": os.path.basename(path),
                "available": exists
            }

            result.append(item)

        return {
            "datasets": result,
            "count": len(result)
        }

    # --------------------------------------------------
    # Tool 2: Dataset overview
    # --------------------------------------------------

    def get_data_overview(self, dataset):

        path = self._get_dataset_path(dataset)

        row_count = 0

        file_obj = self._open_csv(path)

        try:

            reader = csv.DictReader(file_obj)

            headers = self._get_headers(reader)

            for row in reader:
                row_count += 1

        finally:
            file_obj.close()

        return {
            "dataset": dataset,
            "file_name": os.path.basename(path),
            "columns": headers,
            "column_count": len(headers),
            "row_count": row_count,
            "file_size_bytes": os.path.getsize(path)
        }

    # --------------------------------------------------
    # Tool 3: Preview dataset
    # --------------------------------------------------

    def preview_dataset(self, dataset, limit=10):

        path = self._get_dataset_path(dataset)

        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = DEFAULT_PREVIEW_ROWS

        if limit < 1:
            limit = 1

        if limit > MAX_PREVIEW_ROWS:
            limit = MAX_PREVIEW_ROWS

        file_obj = self._open_csv(path)

        try:

            reader = csv.DictReader(file_obj)

            raw_headers = reader.fieldnames

            headers = self._get_headers(reader)

            rows = []

            for row in reader:

                clean_row = {}

                for index, clean_header in enumerate(headers):

                    raw_header = raw_headers[index]

                    value = row.get(raw_header)

                    if value is None:
                        value = ""

                    clean_row[clean_header] = value

                rows.append(clean_row)

                if len(rows) >= limit:
                    break

        finally:
            file_obj.close()

        return {
            "dataset": dataset,
            "columns": headers,
            "preview_count": len(rows),
            "limit": limit,
            "rows": rows
        }

    # --------------------------------------------------
    # Tool registration
    # --------------------------------------------------

    def register(self, registry):

        tools = [
            {
                "name": "list_datasets",
                "description": (
                    "List available CSV datasets that the administrator "
                    "has explicitly configured for the agent."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                },
                "handler": self.list_datasets
            },
            {
                "name": "get_data_overview",
                "description": (
                    "Get the row count, column names, file size and "
                    "basic information about an allowed CSV dataset."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "dataset": {
                            "type": "string",
                            "description": (
                                "Dataset ID from list_datasets."
                            )
                        }
                    },
                    "required": ["dataset"]
                },
                "handler": self.get_data_overview
            },
            {
                "name": "preview_dataset",
                "description": (
                    "Preview the beginning of an allowed CSV dataset. "
                    "Maximum 100 rows."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "dataset": {
                            "type": "string",
                            "description": "Dataset ID."
                        },
                        "limit": {
                            "type": "integer",
                            "description": (
                                "Number of rows to preview, "
                                "maximum 100."
                            )
                        }
                    },
                    "required": ["dataset"]
                },
                "handler": self.preview_dataset
            }
        ]

        for tool in tools:

            # Preferred registration method
            if hasattr(registry, "register_tool"):

                registry.register_tool(
                    name=tool["name"],
                    description=tool["description"],
                    parameters=tool["parameters"],
                    handler=tool["handler"]
                )

            elif hasattr(registry, "register"):

                registry.register(
                    name=tool["name"],
                    description=tool["description"],
                    parameters=tool["parameters"],
                    handler=tool["handler"]
                )

            else:
                raise DataToolsError(
                    "Registry does not support tool registration."
                )

        return registry