"""
Data Cleaning & Reporting Automation Pipeline Runner.
Executes end-to-end data ingestion, profiling, cleaning, Excel report generation,
and HTML summary creation.
"""

import os
import pandas as pd
from generate_sample_data import generate_dirty_sales_data
from cleaner import DataCleaner
from reporter import ReportGenerator

def main():
    print("=" * 65)
    print(" [>] DATA CLEANING & REPORTING AUTOMATION PIPELINE STARTED")
    print("=" * 65)

    input_csv = "dirty_sales_data.csv"
    if not os.path.exists(input_csv):
        print("Dirty dataset not found. Generating fresh synthetic dirty data...")
        input_csv = generate_dirty_sales_data(num_rows=180, output_dir=".")

    print(f"\n[1/4] Ingesting raw dataset from '{input_csv}'...")
    raw_df = pd.read_csv(input_csv, dtype=str)
    
    cleaner = DataCleaner(raw_df)
    initial_health = cleaner.get_quality_report()

    print(f" -> Raw Rows: {initial_health['total_rows']}")
    print(f" -> Initial Null Count: {initial_health['total_nulls']}")
    print(f" -> Initial Duplicate Rows: {initial_health['duplicate_rows']}")
    print(f" -> Initial Quality Score: {initial_health['health_score']}%\n")

    print("[2/4] Running Data Quality Transformation & Sanitization Steps...")
    cleaned_df, audit_log = (
        cleaner
        .sanitize_null_placeholders()
        .remove_duplicates()
        .clean_strings(case_style='title', strip_whitespace=True)
        .convert_numeric_types()
        .standardize_dates(date_columns=['Date'], date_format='%Y-%m-%d')
        .handle_outliers_and_bounds(min_bounds={'Quantity': 0, 'Unit Price': 0})
        .handle_missing_values(numeric_strategy='median', categorical_strategy='mode')
        .execute_full_cleaning_pipeline(date_cols=['Date'], min_bounds={'Quantity': 0, 'Unit Price': 0})
    )

    final_health = cleaner.get_quality_report()
    print(f"\n[3/4] Data Cleaning Complete!")
    print(f" -> Cleaned Rows: {final_health['total_rows']}")
    print(f" -> Remaining Null Count: {final_health['total_nulls']}")
    print(f" -> Final Quality Score: {final_health['health_score']}% (Uplift: +{final_health['health_score'] - initial_health['health_score']}%)")

    # Save cleaned CSV
    output_csv = "cleaned_sales_data.csv"
    cleaned_df.to_csv(output_csv, index=False)
    print(f" -> Saved cleaned CSV dataset to '{output_csv}'")

    print("\n[4/4] Generating Automated Reports...")
    reporter = ReportGenerator(
        raw_df=raw_df,
        cleaned_df=cleaned_df,
        initial_report=initial_health,
        final_report=final_health,
        audit_log=audit_log
    )

    excel_file = reporter.export_excel_report("summary_report.xlsx")
    html_file = reporter.export_html_report("cleaning_report.html")

    print("\n" + "=" * 65)
    print(" [+] PIPELINE COMPLETED SUCCESSFULLY!")
    print(f"  * Cleaned Dataset:  cleaned_sales_data.csv")
    print(f"  * Excel Report:     summary_report.xlsx")
    print(f"  * HTML Executive:   cleaning_report.html")
    print("=" * 65)

if __name__ == "__main__":
    main()
