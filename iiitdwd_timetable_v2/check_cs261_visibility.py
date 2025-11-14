#!/usr/bin/env python3
"""Check if CS261 is visible in CSE-A and CSE-B Sem3 sheets"""

import openpyxl
from pathlib import Path
import os

def get_latest_excel_file():
    """Find the latest Excel file"""
    directory = Path("DATA/OUTPUT")
    pattern = "IIITDWD_24_Sheets_v2_*.xlsx"
    files = list(directory.glob(pattern))
    if not files:
        return None
    files.sort(key=os.path.getmtime, reverse=True)
    return files[0]

def check_cs261_visibility():
    """Check if CS261 is visible in timetable grids and verification tables"""
    latest_file = get_latest_excel_file()
    if not latest_file:
        print("No Excel file found")
        return
    
    print(f"Checking: {latest_file.name}\n")
    wb = openpyxl.load_workbook(latest_file)
    
    sheets_to_check = [
        'CSE-A Sem3 PreMid', 'CSE-A Sem3 PostMid',
        'CSE-B Sem3 PreMid', 'CSE-B Sem3 PostMid'
    ]
    
    print("="*80)
    print("CS261 VISIBILITY CHECK")
    print("="*80)
    
    for sheet_name in sheets_to_check:
        if sheet_name not in wb.sheetnames:
            continue
        
        sheet = wb[sheet_name]
        cs261_in_grid = False
        cs261_in_verification = False
        
        # Check timetable grid (first 100 rows)
        for row in sheet.iter_rows(min_row=1, max_row=100):
            for cell in row:
                if cell.value and 'CS261' in str(cell.value):
                    cs261_in_grid = True
                    break
            if cs261_in_grid:
                break
        
        # Check verification table
        verification_start_row = -1
        rows = list(sheet.iter_rows(values_only=True))
        for i, row in enumerate(rows):
            if row and isinstance(row[0], str) and row[0].strip() == "Code":
                verification_start_row = i
                break
        
        if verification_start_row >= 0:
            headers = [cell.strip() if isinstance(cell, str) else str(cell) for cell in rows[verification_start_row]]
            data_rows = rows[verification_start_row + 1:]
            
            for row_data in data_rows:
                if not row_data or not isinstance(row_data[0], str):
                    continue
                course_code = str(row_data[0]).strip()
                if course_code == 'CS261':
                    cs261_in_verification = True
                    break
        
        status_grid = "✅ FOUND" if cs261_in_grid else "❌ MISSING"
        status_verification = "✅ FOUND" if cs261_in_verification else "❌ MISSING"
        
        print(f"\n{sheet_name}:")
        print(f"  In Timetable Grid: {status_grid}")
        print(f"  In Verification Table: {status_verification}")

if __name__ == "__main__":
    check_cs261_visibility()





