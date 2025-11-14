#!/usr/bin/env python3
"""
Check the structure of the generated Excel file to understand how verification tables are formatted.
"""

import pandas as pd
import os

def check_excel_structure():
    """Check the structure of the latest Excel file"""
    
    # Load the latest generated file
    output_dir = "DATA/OUTPUT"
    files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2") and f.endswith(".xlsx")]
    if not files:
        print("ERROR: No generated timetable files found")
        return
    
    latest_file = sorted(files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    print(f"Checking file: {latest_file}")
    
    # Get all sheet names
    xl_file = pd.ExcelFile(file_path)
    print(f"\nAll sheets: {xl_file.sheet_names}")
    
    # Check the first few sheets
    for sheet_name in xl_file.sheet_names[:3]:
        print(f"\n--- Sheet: {sheet_name} ---")
        try:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            print(f"Shape: {df.shape}")
            print(f"Columns: {list(df.columns)}")
            
            # Look for verification table indicators
            for i, row in df.iterrows():
                for j, cell in enumerate(row):
                    if pd.notna(cell) and ("Course Code" in str(cell) or "Verification" in str(cell) or "Summary" in str(cell)):
                        print(f"Found verification indicator at row {i}, col {j}: {cell}")
                        # Show a few rows around this
                        start_row = max(0, i-2)
                        end_row = min(len(df), i+5)
                        print("Context:")
                        for k in range(start_row, end_row):
                            print(f"  Row {k}: {list(df.iloc[k])}")
                        break
                else:
                    continue
                break
            else:
                print("No verification table found in this sheet")
                
        except Exception as e:
            print(f"Error reading sheet {sheet_name}: {e}")

if __name__ == "__main__":
    check_excel_structure()

