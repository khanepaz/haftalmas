
# -*- coding: utf-8 -*-

"""
Application and Request Context Providers.
Python 3.5 compatible.
"""


class RequestContext(object):

    def __init__(
        self,
        profile,
        all_records=None,
        filtered_records=None,
        line_name=None,
        rejected_records=None
    ):

        self.profile = profile
        self.all_records = list(all_records or [])

        if filtered_records is None:
            filtered_records = self.all_records

        self.filtered_records = list(filtered_records or [])
        self.line_name = line_name
        self.rejected_records = rejected_records

    def get_profile(self):
        return self.profile

    def get_records(self):
        # Backward compatibility:
        # Existing tools continue using filtered records.
        return list(self.filtered_records)

    def get_filtered_records(self):
        return list(self.filtered_records)

    def get_all_records(self):
        return list(self.all_records)

    def get_line_name(self):
        return self.line_name

    def get_rejected_records(self):
        return self.rejected_records

    def has_active_dataset(self):
        return True


class AppContextProvider(object):

    def __init__(self, app):
        self.app = app

    def get_profile(self):
        return self.app.profile

    def get_line_name(self):
        return self.app.line_name

    def get_records(self):
        return self.get_filtered_records()

    def get_filtered_records(self):
        if not self.has_active_dataset():
            return []

        return list(self.app.filtered or [])

    def get_all_records(self):
        if not self.has_active_dataset():
            return []

        return list(self.app.dataset.records or [])

    def get_rejected_records(self):
        if not self.has_active_dataset():
            return None

        return getattr(self.app.dataset, "rejected", None)

    def get_filters(self):
        return dict(self.app.applied or {})

    def has_active_dataset(self):
        return self.app.dataset is not None
