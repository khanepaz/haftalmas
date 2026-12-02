
# -*- coding: utf-8 -*-

"""
Application Context Provider
Provides current Haft Almas application state to AI tools.
Python 3.5 compatible.
"""


class AppContextProvider(object):

    def __init__(self, app):
        self.app = app

    def get_profile(self):
        return self.app.profile

    def get_line_name(self):
        return self.app.line_name

    def get_records(self):

         if not self.has_active_dataset():
              return None

         return list(self.app.filtered or [])

    def get_filters(self):
        return dict(self.app.applied or {})

    def has_active_dataset(self):
        return self.app.dataset is not None
