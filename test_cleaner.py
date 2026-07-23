"""
Unit Tests for Data Cleaner and Reporting Pipeline.
"""

import unittest
import pandas as pd
import numpy as np
from cleaner import DataCleaner

class TestDataCleaner(unittest.TestCase):
    def setUp(self):
        self.dirty_data = {
            "ID": ["1", "2", "3", "3", "4"], # "3" is duplicate
            "Date": ["2023-01-01", "2023/05/12", "12-May-2023", "12-May-2023", "invalid_date"],
            "Name": [" john doe ", "JANE DOE", "N/A", "N/A", "null"],
            "Amount": ["100.5", "-50.0", "200.0", "200.0", "invalid"]
        }
        self.df = pd.DataFrame(self.dirty_data)
        self.cleaner = DataCleaner(self.df)

    def test_null_sanitization(self):
        self.cleaner.sanitize_null_placeholders()
        # "N/A" and "null" should become NaN
        self.assertTrue(pd.isna(self.cleaner.df.loc[2, "Name"]))
        self.assertTrue(pd.isna(self.cleaner.df.loc[4, "Name"]))

    def test_deduplication(self):
        initial_len = len(self.cleaner.df)
        self.cleaner.remove_duplicates()
        self.assertEqual(len(self.cleaner.df), initial_len - 1)

    def test_string_cleaning(self):
        self.cleaner.clean_strings(columns=["Name"], case_style="title")
        self.assertEqual(self.cleaner.df.loc[0, "Name"], "John Doe")

    def test_date_standardization(self):
        self.cleaner.standardize_dates(date_columns=["Date"], date_format="%Y-%m-%d")
        self.assertEqual(self.cleaner.df.loc[0, "Date"], "2023-01-01")
        self.assertEqual(self.cleaner.df.loc[1, "Date"], "2023-05-12")
        self.assertTrue(pd.isna(self.cleaner.df.loc[4, "Date"]))

    def test_outliers_bounds(self):
        self.cleaner.convert_numeric_types(columns=["Amount"])
        self.cleaner.handle_outliers_and_bounds(min_bounds={"Amount": 0})
        # -50.0 should be absolute value 50.0
        self.assertEqual(self.cleaner.df.loc[1, "Amount"], 50.0)

if __name__ == "__main__":
    unittest.main()
