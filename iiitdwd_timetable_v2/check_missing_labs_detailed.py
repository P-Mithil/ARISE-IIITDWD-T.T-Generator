#!/usr/bin/env python3
"""Check which labs are missing from the timetable"""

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

def check_missing_labs():
    """Check for missing labs in verification tables"""
    latest_file = get_latest_excel_file()
    if not latest_file:
        print("No Excel file found")
        return
    
    print(f"Checking: {latest_file.name}\n")
    wb = openpyxl.load_workbook(latest_file)
    
    missing_labs = []
    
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
            if not row_data or not isinstance(row[0], str) or row[0].strip() == "":
                continue
            
            if len(row_data) < len(headers):
                continue
                
            course_info = dict(zip(headers, row_data))
            course_code = course_info.get('Code', 'N/A')
            if not isinstance(course_code, str):
                continue
            course_code = course_code.strip()
            course_name = course_info.get('Course Name', 'N/A')
            labs_req_sched = course_info.get('Labs (Req/Sched)', '0/0')
            
            if course_code == "Code" or course_code == "N/A" or not course_code:
                continue
            
            try:
                if isinstance(labs_req_sched, str) and '/' in labs_req_sched:
                    req_labs, sched_labs = map(int, labs_req_sched.split('/'))
                    if req_labs > 0 and sched_labs < req_labs:
                        missing_labs.append({
                            'sheet': sheet_name,
                            'code': course_code,
                            'name': course_name,
                            'required': req_labs,
                            'scheduled': sched_labs,
                            'missing': req_labs - sched_labs
                        })
            except Exception as e:
                continue
    
    if missing_labs:
        print("="*80)
        print("MISSING LABS FOUND:")
        print("="*80)
        for item in missing_labs:
            print(f"\n{item['sheet']}: {item['code']} - {item['name']}")
            print(f"  Required: {item['required']} labs")
            print(f"  Scheduled: {item['scheduled']} labs")
            print(f"  Missing: {item['missing']} labs")
        print("\n" + "="*80)
        return False
    else:
        print("✅ All labs are scheduled correctly!")
        return True

if __name__ == "__main__":
    check_missing_labs()





