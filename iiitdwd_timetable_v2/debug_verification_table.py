#!/usr/bin/env python3
"""
Debug script to check if verification table is being written correctly.
"""

import pandas as pd
import os
from openpyxl import load_workbook

def debug_verification_table():
    """Debug the verification table in the generated Excel file"""
    
    # Load the latest generated file
    output_dir = "DATA/OUTPUT"
    files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2") and f.endswith(".xlsx")]
    if not files:
        print("ERROR: No generated timetable files found")
        return
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    print(f"Debugging file: {latest_file}")
    
    # Load with openpyxl to get more detailed info
    wb = load_workbook(file_path)
    sheet_names = wb.sheetnames
    print(f"Sheet names: {sheet_names}")
    
    # Check the first sheet in detail
    first_sheet = sheet_names[0]
    print(f"\n--- Detailed analysis of sheet: {first_sheet} ---")
    
    ws = wb[first_sheet]
    print(f"Max row: {ws.max_row}")
    print(f"Max column: {ws.max_column}")
    
    # Look for verification table indicators
    found_verification = False
    for row in range(1, ws.max_row + 1):
        for col in range(1, ws.max_column + 1):
            cell = ws.cell(row=row, column=col)
            if cell.value and ("Course Code" in str(cell.value) or "Verification" in str(cell.value) or "Code" in str(cell.value)):
                print(f"Found verification indicator at row {row}, col {col}: {cell.value}")
                found_verification = True
                
                # Show context around this cell
                print("Context (5 rows before and after):")
                for r in range(max(1, row-5), min(ws.max_row + 1, row+6)):
                    row_data = []
                    for c in range(1, min(ws.max_column + 1, 11)):  # Show first 10 columns
                        cell_val = ws.cell(row=r, column=c).value
                        row_data.append(str(cell_val) if cell_val is not None else "")
                    print(f"  Row {r}: {row_data}")
                break
        if found_verification:
            break
    
    if not found_verification:
        print("No verification table found in this sheet")
        print("Last 10 rows of the sheet:")
        for row in range(max(1, ws.max_row - 9), ws.max_row + 1):
            row_data = []
            for col in range(1, min(ws.max_column + 1, 11)):
                cell_val = ws.cell(row=row, column=col).value
                row_data.append(str(cell_val) if cell_val is not None else "")
            print(f"  Row {row}: {row_data}")

if __name__ == "__main__":
    debug_verification_table()

