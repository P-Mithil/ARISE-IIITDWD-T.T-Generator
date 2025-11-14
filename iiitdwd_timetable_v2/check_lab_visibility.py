#!/usr/bin/env python3
"""Check if CS161 and CS263 labs are visible in the timetable"""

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

def check_lab_visibility():
    """Check if CS161 and CS263 labs are visible in timetable grids"""
    latest_file = get_latest_excel_file()
    if not latest_file:
        print("No Excel file found")
        return
    
    print(f"Checking: {latest_file.name}\n")
    wb = openpyxl.load_workbook(latest_file)
    
    sections_to_check = [
        'CSE-A Sem1 PreMid', 'CSE-A Sem1 PostMid',
        'CSE-A Sem3 PreMid', 'CSE-A Sem3 PostMid',
        'CSE-B Sem1 PreMid', 'CSE-B Sem1 PostMid',
        'CSE-B Sem3 PreMid', 'CSE-B Sem3 PostMid',
        'DSAI-A Sem1 PreMid', 'DSAI-A Sem1 PostMid',
        'DSAI-A Sem3 PreMid', 'DSAI-A Sem3 PostMid',
        'ECE-A Sem1 PreMid', 'ECE-A Sem1 PostMid',
        'ECE-A Sem3 PreMid', 'ECE-A Sem3 PostMid'
    ]
    
    print("="*80)
    print("LAB VISIBILITY CHECK")
    print("="*80)
    
    for sheet_name in sections_to_check:
        if sheet_name not in wb.sheetnames:
            continue
        
        sheet = wb[sheet_name]
        cs161_found = False
        cs263_found = False
        
        # Check timetable grid (first 100 rows)
        for row in sheet.iter_rows(min_row=1, max_row=100):
            for cell in row:
                if cell.value:
                    cell_str = str(cell.value)
                    if 'CS161-LAB' in cell_str:
                        cs161_found = True
                    if 'CS263-LAB' in cell_str:
                        cs263_found = True
        
        # Determine what should be there
        if 'Sem1' in sheet_name:
            should_have_cs161 = True
            should_have_cs263 = False
        elif 'Sem3' in sheet_name:
            should_have_cs161 = False
            should_have_cs263 = True
        else:
            should_have_cs161 = False
            should_have_cs263 = False
        
        status_cs161 = "✅" if (cs161_found == should_have_cs161) else "❌"
        status_cs263 = "✅" if (cs263_found == should_have_cs263) else "❌"
        
        print(f"\n{sheet_name}:")
        if should_have_cs161:
            print(f"  CS161-LAB: {status_cs161} {'FOUND' if cs161_found else 'MISSING'}")
        if should_have_cs263:
            print(f"  CS263-LAB: {status_cs263} {'FOUND' if cs263_found else 'MISSING'}")

if __name__ == "__main__":
    check_lab_visibility()





