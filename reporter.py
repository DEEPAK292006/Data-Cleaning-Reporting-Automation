"""
Report Generator Module for Data Cleaning & Reporting Automation.
Produces styled Excel Workbooks (with KPI summaries, data validation, audit logs)
and standalone HTML Executive Data Quality Reports with interactive visual metrics.
"""

import os
import json
import pandas as pd
from datetime import datetime

class ReportGenerator:
    def __init__(self, raw_df: pd.DataFrame, cleaned_df: pd.DataFrame, initial_report: dict, final_report: dict, audit_log: list):
        self.raw_df = raw_df
        self.cleaned_df = cleaned_df
        self.initial_report = initial_report
        self.final_report = final_report
        self.audit_log = audit_log

    def export_excel_report(self, filepath: str = "summary_report.xlsx"):
        """Generate a styled multi-sheet Excel workbook with summary KPIs and cleaned dataset."""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            # Fallback to standard pandas write if openpyxl is missing
            with pd.ExcelWriter(filepath, engine='openpyxl' if 'openpyxl' in sys.modules else None) as writer:
                self.cleaned_df.to_excel(writer, sheet_name="Cleaned Data", index=False)
                pd.DataFrame(self.audit_log).to_excel(writer, sheet_name="Audit Log", index=False)
            print(f"Basic Excel report exported to '{filepath}'")
            return filepath

        wb = openpyxl.Workbook()
        
        # Sheet 1: Executive KPI Dashboard
        ws_summary = wb.active
        ws_summary.title = "Executive Summary"
        ws_summary.views.sheetView[0].showGridLines = True

        # Header Title Banner
        ws_summary.merge_cells("A1:F2")
        header_cell = ws_summary["A1"]
        header_cell.value = "📊 DATA CLEANING & REPORTING AUTOMATION EXECUTIVE SUMMARY"
        header_cell.font = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
        header_cell.fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_cell.alignment = Alignment(horizontal="center", vertical="center")

        # KPI Metric Cards
        kpis = [
            ("Raw Records", f"{self.initial_report['total_rows']:,}", "3B82F6"),
            ("Cleaned Records", f"{self.final_report['total_rows']:,}", "10B981"),
            ("Duplicates Fixed", f"{self.initial_report['duplicate_rows']:,}", "F59E0B"),
            ("Null Values Fixed", f"{self.initial_report['total_nulls']:,}", "EF4444"),
            ("Quality Score (Before)", f"{self.initial_report['health_score']}%", "6366F1"),
            ("Quality Score (After)", f"{self.final_report['health_score']}%", "059669")
        ]

        row = 4
        col = 1
        for title, val, color in kpis:
            col_letter_start = get_column_letter(col)
            col_letter_end = get_column_letter(col + 1)
            
            # Title cell
            ws_summary.merge_cells(f"{col_letter_start}{row}:{col_letter_end}{row}")
            t_cell = ws_summary[f"{col_letter_start}{row}"]
            t_cell.value = title.upper()
            t_cell.font = Font(name="Segoe UI", size=9, bold=True, color="FFFFFF")
            t_cell.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")
            t_cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Value cell
            ws_summary.merge_cells(f"{col_letter_start}{row+1}:{col_letter_end}{row+2}")
            v_cell = ws_summary[f"{col_letter_start}{row+1}"]
            v_cell.value = val
            v_cell.font = Font(name="Segoe UI", size=16, bold=True, color="1E293B")
            v_cell.fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
            v_cell.alignment = Alignment(horizontal="center", vertical="center")
            
            col += 2
            if col > 6:
                col = 1
                row += 4

        # Audit Log Table in Summary Sheet
        ws_summary.cell(row=12, column=1, value="AUTOMATION AUDIT TRAIL LOG").font = Font(name="Segoe UI", size=12, bold=True, color="0F172A")
        
        headers_audit = ["Timestamp", "Action", "Transformation Details", "Records Affected"]
        for c_idx, h in enumerate(headers_audit, 1):
            cell = ws_summary.cell(row=13, column=c_idx, value=h)
            cell.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
            cell.alignment = Alignment(horizontal="left", vertical="center")

        for r_idx, log_entry in enumerate(self.audit_log, 14):
            ws_summary.cell(row=r_idx, column=1, value=log_entry.get("timestamp", ""))
            ws_summary.cell(row=r_idx, column=2, value=log_entry.get("action", ""))
            ws_summary.cell(row=r_idx, column=3, value=log_entry.get("details", ""))
            ws_summary.cell(row=r_idx, column=4, value=log_entry.get("affected_records", 0))

        # Sheet 2: Cleaned Dataset
        ws_data = wb.create_sheet(title="Cleaned Data")
        ws_data.views.sheetView[0].showGridLines = True

        # Header formatting for dataset
        cols = list(self.cleaned_df.columns)
        for c_idx, col_name in enumerate(cols, 1):
            cell = ws_data.cell(row=1, column=c_idx, value=col_name)
            cell.font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Data rows
        for r_idx, row_vals in enumerate(self.cleaned_df.values, 2):
            for c_idx, val in enumerate(row_vals, 1):
                # Handle pandas NaN / NaT for openpyxl export safety
                if pd.isna(val):
                    val = None
                cell = ws_data.cell(row=r_idx, column=c_idx, value=val)
                # Alternating row zebra fill
                if r_idx % 2 == 0:
                    cell.fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
                cell.font = Font(name="Segoe UI", size=9)

        # Auto-adjust column widths
        for sheet in wb.worksheets:
            for col in sheet.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col:
                    if cell.value:
                        max_len = max(max_len, len(str(cell.value)))
                sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)

        wb.save(filepath)
        print(f"Styled Excel report successfully created at '{filepath}'")
        return filepath

    def export_html_report(self, filepath: str = "cleaning_report.html"):
        """Generate a standalone responsive HTML Data Health and Summary Report."""
        timestamp = datetime.now().strftime("%B %d, %Y - %H:%M:%S")
        
        audit_rows_html = ""
        for item in self.audit_log:
            audit_rows_html += f"""
            <tr>
                <td><span class="badge badge-action">{item.get('action')}</span></td>
                <td>{item.get('details')}</td>
                <td><span class="count-pill">{item.get('affected_records')}</span></td>
                <td style="color:#64748b; font-size:12px;">{item.get('timestamp')}</td>
            </tr>
            """

        column_null_breakdown = ""
        for col, count in self.initial_report['column_nulls'].items():
            cleaned_nulls = self.final_report['column_nulls'].get(col, 0)
            status_badge = '<span class="status-clean">Fixed</span>' if count > 0 and cleaned_nulls == 0 else '<span class="status-ok">Clean</span>'
            column_null_breakdown += f"""
            <tr>
                <td><strong>{col}</strong></td>
                <td><span class="count-pill initial-pill">{count}</span></td>
                <td><span class="count-pill final-pill">{cleaned_nulls}</span></td>
                <td>{status_badge}</td>
            </tr>
            """

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Cleaning & Quality Report</title>
    <style>
        :root {{
            --bg-dark: #0f172a;
            --card-bg: #1e293b;
            --accent-blue: #3b82f6;
            --accent-green: #10b981;
            --accent-amber: #f59e0b;
            --accent-red: #ef4444;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --border-color: #334155;
        }}
        body {{
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            background-color: var(--bg-dark);
            color: var(--text-main);
            margin: 0;
            padding: 30px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        .header {{
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            border: 1px solid var(--border-color);
            padding: 24px;
            border-radius: 16px;
            box-shadow: 0 10px 25px -5px rgba(0,0,0,0.3);
            margin-bottom: 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .header h1 {{
            margin: 0 0 6px 0;
            font-size: 24px;
            color: #ffffff;
        }}
        .subtext {{
            color: var(--text-muted);
            font-size: 14px;
            margin: 0;
        }}
        .grid-kpi {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 16px;
            margin-bottom: 24px;
        }}
        .kpi-card {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            transition: transform 0.2s ease;
        }}
        .kpi-card:hover {{
            transform: translateY(-3px);
        }}
        .kpi-label {{
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: var(--text-muted);
            margin-bottom: 8px;
        }}
        .kpi-val {{
            font-size: 28px;
            font-weight: 700;
        }}
        .kpi-val.blue {{ color: var(--accent-blue); }}
        .kpi-val.green {{ color: var(--accent-green); }}
        .kpi-val.amber {{ color: var(--accent-amber); }}
        .kpi-val.red {{ color: var(--accent-red); }}
        
        .section-card {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 24px;
        }}
        .section-title {{
            font-size: 18px;
            font-weight: 600;
            margin-top: 0;
            margin-bottom: 16px;
            display: flex;
            align-items: center;
            gap: 8px;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 12px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 14px;
        }}
        th {{
            background-color: #0f172a;
            color: var(--text-muted);
            text-align: left;
            padding: 12px;
            font-weight: 600;
            border-bottom: 1px solid var(--border-color);
        }}
        td {{
            padding: 12px;
            border-bottom: 1px solid var(--border-color);
        }}
        tr:last-child td {{
            border-bottom: none;
        }}
        .badge {{
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }}
        .badge-action {{
            background: rgba(59, 130, 246, 0.2);
            color: #60a5fa;
            border: 1px solid rgba(59, 130, 246, 0.3);
        }}
        .count-pill {{
            background: #334155;
            padding: 2px 8px;
            border-radius: 6px;
            font-weight: 600;
        }}
        .initial-pill {{ color: #fca5a5; }}
        .final-pill {{ color: #86efac; }}
        .status-clean {{
            color: #34d399;
            font-weight: 600;
        }}
        .status-ok {{
            color: #94a3b8;
        }}
        .footer {{
            text-align: center;
            color: var(--text-muted);
            font-size: 13px;
            margin-top: 40px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>⚡ Data Cleaning & Reporting Audit Summary</h1>
                <p class="subtext">Automated Data Quality Audit Generated on {timestamp}</p>
            </div>
            <div>
                <span class="badge" style="background: rgba(16, 185, 129, 0.2); color: #34d399; font-size: 14px; padding: 8px 16px;">
                    Quality Score: {self.final_report['health_score']}%
                </span>
            </div>
        </div>

        <div class="grid-kpi">
            <div class="kpi-card">
                <div class="kpi-label">Initial Records</div>
                <div class="kpi-val blue">{self.initial_report['total_rows']:,}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Cleaned Records</div>
                <div class="kpi-val green">{self.final_report['total_rows']:,}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Duplicates Fixed</div>
                <div class="kpi-val amber">{self.initial_report['duplicate_rows']:,}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Nulls Processed</div>
                <div class="kpi-val red">{self.initial_report['total_nulls']:,}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Quality Uplift</div>
                <div class="kpi-val green">+{self.final_report['health_score'] - self.initial_report['health_score']}%</div>
            </div>
        </div>

        <div class="section-card">
            <div class="section-title">🔍 Column-Level Data Quality Breakdown</div>
            <table>
                <thead>
                    <tr>
                        <th>Column Name</th>
                        <th>Initial Missing Values</th>
                        <th>Cleaned Missing Values</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {column_null_breakdown}
                </tbody>
            </table>
        </div>

        <div class="section-card">
            <div class="section-title">📋 Automated Transformation Audit Trail</div>
            <table>
                <thead>
                    <tr>
                        <th>Action</th>
                        <th>Transformation Details</th>
                        <th>Records Affected</th>
                        <th>Timestamp</th>
                    </tr>
                </thead>
                <tbody>
                    {audit_rows_html}
                </tbody>
            </table>
        </div>

        <div class="footer">
            <p>Data Cleaning & Reporting Automation System | Generated with Python & OpenPyXL Automation Engine</p>
        </div>
    </div>
</body>
</html>
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html_content)
            
        print(f"HTML Executive Report successfully saved to '{filepath}'")
        return filepath
