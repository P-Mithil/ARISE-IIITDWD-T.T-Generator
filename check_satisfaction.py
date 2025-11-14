#!/usr/bin/env python3
"""Check which courses are UNSATISFIED in the verification tables"""

import openpyxl
import glob
import os

# Find latest timetable
output_dirs = [
    os.path.join(os.path.dirname(__file__), "DATA", "OUTPUT"),
    os.path.join(os.path.dirname(__file__), "iiitdwd_timetable_v2", "DATA", "OUTPUT"),
    "DATA/OUTPUT",
    "iiitdwd_timetable_v2/DATA/OUTPUT"
]
excel_files = []
for output_dir in output_dirs:
    if os.path.exists(output_dir):
        excel_files.extend(glob.glob(os.path.join(output_dir, "IIITDWD_24_Sheets_v2_*.xlsx")))

if not excel_files:
    print("No timetable file found")
    exit(1)

excel_files.sort(reverse=True)
latest_file = excel_files[0]
print(f"Checking: {os.path.basename(latest_file)}\n")

wb = openpyxl.load_workbook(latest_file)

unsatisfied_courses = []

for sheet_name in wb.sheetnames:
    if sheet_name == 'Summary':
        continue
    
    sheet = wb[sheet_name]
    
    # Find verification table
    verification_start = None
    for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
        if row and row[0] == "Code":
            verification_start = row_idx
            break
    
    if not verification_start:
        continue
    
    # Check each course in verification table
    for row_idx in range(verification_start + 1, verification_start + 200):
        row = sheet[row_idx]
        if not row[0].value:
            break
        
        course_code = str(row[0].value).strip()
        if len(row) > 9:
            status = str(row[9].value).strip() if row[9].value else ''
            
            if status == 'UNSATISFIED':
                # Get details
                course_name = str(row[1].value) if row[1].value else ''
                ltpsc = str(row[3].value) if row[3].value else ''
                req_sch_lectures = str(row[6].value) if row[6].value else ''
                req_sch_tutorials = str(row[7].value) if row[7].value else ''
                req_sch_labs = str(row[8].value) if row[8].value else ''
                issue = str(row[10].value) if len(row) > 10 and row[10].value else ''
                
                unsatisfied_courses.append({
                    'sheet': sheet_name,
                    'course': course_code,
                    'name': course_name,
                    'ltpsc': ltpsc,
                    'lectures': req_sch_lectures,
                    'tutorials': req_sch_tutorials,
                    'labs': req_sch_labs,
                    'issue': issue
                })

print("="*80)
print("UNSATISFIED COURSES")
print("="*80)

if unsatisfied_courses:
    for item in unsatisfied_courses:
        print(f"\nSheet: {item['sheet']}")
        print(f"Course: {item['course']} - {item['name']}")
        print(f"LTPSC: {item['ltpsc']}")
        print(f"Lectures: {item['lectures']}")
        print(f"Tutorials: {item['tutorials']}")
        print(f"Labs: {item['labs']}")
        print(f"Issue: {item['issue']}")
    print(f"\n\nTotal UNSATISFIED courses: {len(unsatisfied_courses)}")
else:
    print("\n[OK] ALL COURSES ARE SATISFIED!")

