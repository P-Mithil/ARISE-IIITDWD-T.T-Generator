#!/usr/bin/env python3
"""Verify CS261 visibility and course count"""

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

def verify_cs261_and_courses():
    """Verify CS261 and course counts"""
    latest_file = get_latest_excel_file()
    if not latest_file:
        print("No Excel file found")
        return
    
    print(f"Checking: {latest_file.name}\n")
    wb = openpyxl.load_workbook(latest_file)
    
    print("="*80)
    print("CS261 VERIFICATION")
    print("="*80)
    
    # Check CS261 in CSE-B Sem3 PostMid
    sheet_name = "CSE-B Sem3 PostMid"
    if sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        cs261_found_in_grid = False
        cs261_found_in_verification = False
        
        # Check timetable grid
        for row in sheet.iter_rows(min_row=1, max_row=100):
            for cell in row:
                if cell.value and 'CS261' in str(cell.value):
                    cs261_found_in_grid = True
                    print(f"  ✅ CS261 found in timetable grid at row {cell.row}, col {cell.column}")
                    break
            if cs261_found_in_grid:
                break
        
        # Check verification table
        rows = list(sheet.iter_rows(values_only=True))
        for i, row in enumerate(rows):
            if row and isinstance(row[0], str) and row[0].strip() == "Code":
                headers = [cell.strip() if isinstance(cell, str) else str(cell) for cell in row]
                data_rows = rows[i + 1:]
                for row_data in data_rows:
                    if row_data and isinstance(row_data[0], str):
                        course_code = str(row_data[0]).strip()
                        if course_code == 'CS261':
                            cs261_found_in_verification = True
                            print(f"  ✅ CS261 found in verification table")
                            break
                break
        
        if not cs261_found_in_grid:
            print(f"  ❌ CS261 NOT found in timetable grid for {sheet_name}")
        if not cs261_found_in_verification:
            print(f"  ❌ CS261 NOT found in verification table for {sheet_name}")
    
    print("\n" + "="*80)
    print("COURSE COUNT VERIFICATION")
    print("="*80)
    
    total_courses = 0
    satisfied_courses = 0
    unsatisfied_courses = 0
    
    for sheet_name in wb.sheetnames:
        if "Sem" not in sheet_name or "Verification" in sheet_name:
            continue
        
        sheet = wb[sheet_name]
        rows = list(sheet.iter_rows(values_only=True))
        
        # Find verification table
        verification_start_row = -1
        for i, row in enumerate(rows):
            if row and isinstance(row[0], str) and row[0].strip() == "Code":
                verification_start_row = i
                break
        
        if verification_start_row == -1:
            continue
        
        headers = [cell.strip() if isinstance(cell, str) else str(cell) for cell in rows[verification_start_row]]
        data_rows = rows[verification_start_row + 1:]
        
        for row_data in data_rows:
            if not row_data or not isinstance(row_data[0], str) or row_data[0].strip() == "":
                continue
            
            course_info = dict(zip(headers, row_data))
            course_code = course_info.get('Code', 'N/A').strip()
            status = course_info.get('Status', 'N/A').strip()
            
            if course_code == "Code":
                continue
            
            total_courses += 1
            if status == 'SATISFIED':
                satisfied_courses += 1
            else:
                unsatisfied_courses += 1
    
    print(f"Total courses checked: {total_courses}")
    print(f"Satisfied courses: {satisfied_courses}")
    print(f"Unsatisfied courses: {unsatisfied_courses}")
    
    if unsatisfied_courses == 0:
        print("\n✅ ALL COURSES ARE SATISFIED!")
    else:
        print(f"\n⚠️  {unsatisfied_courses} courses are unsatisfied")

if __name__ == "__main__":
    verify_cs261_and_courses()





