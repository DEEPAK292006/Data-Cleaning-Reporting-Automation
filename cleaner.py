"""
Data Cleaner Module for Data Cleaning & Reporting Automation.
Provides comprehensive cleaning, normalization, missing value imputation, deduplication,
date standardization, and numerical outlier remediation.
"""

import pandas as pd
import numpy as np
import re
from datetime import datetime

class DataCleaner:
    def __init__(self, df: pd.DataFrame):
        """Initialize cleaner with a target pandas DataFrame."""
        self.raw_df = df.copy()
        self.df = df.copy()
        self.audit_log = []
        self.initial_shape = df.shape

    def log(self, action: str, details: str, affected_count: int = 0):
        """Record a cleaning step in the audit log."""
        self.audit_log.append({
            "action": action,
            "details": details,
            "affected_records": affected_count,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })

    def get_quality_report(self) -> dict:
        """Analyze current dataset health and return summary statistics."""
        null_counts = self.df.isnull().sum().to_dict()
        total_rows = len(self.df)
        total_nulls = sum(null_counts.values())
        duplicate_rows = int(self.df.duplicated().sum())
        
        # Check for placeholder string nulls like "N/A", "null", ""
        string_nulls = 0
        for col in self.df.select_dtypes(include=['object']):
            string_nulls += self.df[col].astype(str).str.strip().str.lower().isin(['n/a', 'na', 'null', 'none', '', 'nan']).sum()

        health_score = max(0, min(100, int(100 - ((total_nulls + duplicate_rows * 2) / max(1, total_rows * len(self.df.columns)) * 100))))

        return {
            "total_rows": total_rows,
            "total_columns": len(self.df.columns),
            "total_nulls": total_nulls,
            "string_placeholders": int(string_nulls),
            "duplicate_rows": duplicate_rows,
            "health_score": health_score,
            "column_nulls": null_counts,
            "column_dtypes": {col: str(dtype) for col, dtype in self.df.dtypes.items()}
        }

    def sanitize_null_placeholders(self, custom_placeholders=None):
        """Replace string representations of missing values with actual np.nan."""
        placeholders = {'n/a', 'na', 'null', 'none', '', 'nan', 'invalid_date', 'unknown', '?'}
        if custom_placeholders:
            placeholders.update([p.lower() for p in custom_placeholders])
            
        replaced_count = 0
        for col in self.df.select_dtypes(include=['object', 'string']).columns:
            mask = self.df[col].astype(str).str.strip().str.lower().isin(placeholders)
            col_replaced = mask.sum()
            if col_replaced > 0:
                self.df.loc[mask, col] = np.nan
                replaced_count += col_replaced

        if replaced_count > 0:
            self.log("Sanitize Null Placeholders", f"Converted {replaced_count} placeholder strings (e.g. 'N/A', 'null') to standard NaN", replaced_count)
        return self

    def remove_duplicates(self, subset=None, keep='first'):
        """Remove duplicate rows from the dataset."""
        before = len(self.df)
        self.df = self.df.drop_duplicates(subset=subset, keep=keep)
        removed = before - len(self.df)
        if removed > 0:
            self.log("Deduplication", f"Removed {removed} duplicate rows (keep='{keep}')", removed)
        return self

    def clean_strings(self, columns=None, case_style='title', strip_whitespace=True):
        """Clean string columns: trim whitespace and standardize casing."""
        target_cols = columns if columns else self.df.select_dtypes(include=['object', 'string']).columns
        modified_total = 0
        
        for col in target_cols:
            if col not in self.df.columns:
                continue
            
            s = self.df[col].dropna().astype(str)
            if strip_whitespace:
                s = s.str.strip()
                s = s.str.replace(r'\s+', ' ', regex=True) # remove internal multiple spaces
                
            if case_style == 'title':
                s = s.str.title()
            elif case_style == 'upper':
                s = s.str.upper()
            elif case_style == 'lower':
                s = s.str.lower()
                
            self.df.loc[s.index, col] = s
            modified_total += len(s)

        self.log("String Standardization", f"Standardized text casing ({case_style}) & stripped whitespace on columns: {list(target_cols)}", modified_total)
        return self

    def standardize_dates(self, date_columns, date_format="%Y-%m-%d"):
        """Parse mixed date string formats and convert to standardized format."""
        if isinstance(date_columns, str):
            date_columns = [date_columns]

        for col in date_columns:
            if col not in self.df.columns:
                continue

            parsed_series = pd.to_datetime(self.df[col], errors='coerce', format='mixed')
            unparseable = self.df[col].notnull() & parsed_series.isnull()
            unparseable_count = unparseable.sum()
            
            # Format valid dates
            valid_mask = parsed_series.notnull()
            self.df.loc[valid_mask, col] = parsed_series[valid_mask].dt.strftime(date_format)
            self.df.loc[unparseable, col] = np.nan # Mark invalid date strings as NaN

            self.log("Date Standardization", f"Converted column '{col}' to '{date_format}'. Flagged {unparseable_count} invalid dates as NaN.", len(parsed_series))
        return self

    def convert_numeric_types(self, columns=None):
        """Cast numeric string columns to int/float and handle non-numeric values."""
        target_cols = columns if columns else self.df.columns
        for col in target_cols:
            if col not in self.df.columns:
                continue
            converted = pd.to_numeric(self.df[col], errors='coerce')
            if converted.notnull().sum() > 0:
                self.df[col] = converted
                self.log("Numeric Casting", f"Converted column '{col}' to numeric data type", converted.notnull().sum())
        return self

    def handle_missing_values(self, numeric_strategy='median', categorical_strategy='mode', custom_fills=None):
        """Impute or handle missing values across columns."""
        if custom_fills:
            for col, val in custom_fills.items():
                if col in self.df.columns and self.df[col].isnull().sum() > 0:
                    cnt = self.df[col].isnull().sum()
                    self.df[col] = self.df[col].fillna(val)
                    self.log("Missing Value Imputation", f"Filled {cnt} missing values in '{col}' with custom value '{val}'", cnt)

        # Process remaining numeric columns
        num_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in num_cols:
            null_count = self.df[col].isnull().sum()
            if null_count == 0:
                continue
            if numeric_strategy == 'mean':
                fill_val = round(self.df[col].mean(), 2)
            elif numeric_strategy == 'median':
                fill_val = round(self.df[col].median(), 2)
            elif numeric_strategy == 'zero':
                fill_val = 0
            elif numeric_strategy == 'drop':
                self.df = self.df.dropna(subset=[col])
                self.log("Drop Missing Rows", f"Dropped {null_count} rows with missing numeric value in '{col}'", null_count)
                continue
            else:
                fill_val = 0

            self.df[col] = self.df[col].fillna(fill_val)
            self.log("Missing Value Imputation", f"Imputed {null_count} missing values in '{col}' using {numeric_strategy} ({fill_val})", null_count)

        # Process remaining categorical columns
        cat_cols = [c for c in self.df.columns if c not in num_cols]
        for col in cat_cols:
            null_count = self.df[col].isnull().sum()
            if null_count == 0:
                continue
            if categorical_strategy == 'mode' and not self.df[col].mode().empty:
                fill_val = self.df[col].mode()[0]
            elif categorical_strategy == 'unknown':
                fill_val = "Unknown"
            elif categorical_strategy == 'drop':
                self.df = self.df.dropna(subset=[col])
                self.log("Drop Missing Rows", f"Dropped {null_count} rows with missing text in '{col}'", null_count)
                continue
            else:
                fill_val = "N/A"

            self.df[col] = self.df[col].fillna(fill_val)
            self.log("Missing Value Imputation", f"Imputed {null_count} missing values in '{col}' with '{fill_val}'", null_count)

        return self

    def handle_outliers_and_bounds(self, min_bounds=None, max_bounds=None, iqr_factor=1.5):
        """Fix out-of-bound numerical values (e.g. negative prices) or clip via IQR bounds."""
        # Ensure target numerical columns are numeric type
        if min_bounds:
            for col, min_val in min_bounds.items():
                if col in self.df.columns:
                    self.df[col] = pd.to_numeric(self.df[col], errors='coerce')
                    invalid_mask = self.df[col] < min_val
                    cnt = invalid_mask.sum()
                    if cnt > 0:
                        self.df.loc[invalid_mask, col] = self.df.loc[invalid_mask, col].abs()
                        self.log("Domain Boundary Fix", f"Corrected {cnt} values in '{col}' below min bound {min_val} using absolute value", cnt)

        num_cols = self.df.select_dtypes(include=[np.number]).columns
        for col in num_cols:
            if col in (min_bounds or {}):
                continue
            q1 = self.df[col].quantile(0.25)
            q3 = self.df[col].quantile(0.75)
            iqr = q3 - q1
            lower_bound = q1 - (iqr_factor * iqr)
            upper_bound = q3 + (iqr_factor * iqr)
            
            outliers = (self.df[col] < lower_bound) | (self.df[col] > upper_bound)
            outlier_cnt = outliers.sum()
            
            if outlier_cnt > 0:
                self.df[col] = self.df[col].clip(lower=lower_bound, upper=upper_bound)
                self.log("Outlier Clipping", f"Clipped {outlier_cnt} outliers in '{col}' to range [{round(lower_bound, 2)}, {round(upper_bound, 2)}]", outlier_cnt)

        return self

    def execute_full_cleaning_pipeline(self, date_cols=None, min_bounds=None):
        """Execute standard complete cleaning pipeline sequence."""
        self.sanitize_null_placeholders()
        self.remove_duplicates()
        self.clean_strings()
        self.convert_numeric_types()
        if date_cols:
            self.standardize_dates(date_cols)
        self.handle_outliers_and_bounds(min_bounds=min_bounds)
        self.handle_missing_values(numeric_strategy='median', categorical_strategy='mode')
        return self.df, self.audit_log
