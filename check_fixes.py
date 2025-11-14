#!/usr/bin/env python3
"""Quick check for CS261 visibility and lab assignments"""

import openpyxl
import os
import glob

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

# Check CS261 visibility
print("="*80)
print("CS261 VISIBILITY CHECK")
print("="*80)

expected_sheets = ['CSE-A Sem3 PreMid', 'CSE-B Sem3 PostMid']
cs261_results = {}

for sheet_name in expected_sheets:
    if sheet_name not in wb.sheetnames:
        print(f"Sheet '{sheet_name}' NOT FOUND")
        continue
    
    sheet = wb[sheet_name]
    cs261_results[sheet_name] = {'grid': False, 'verification': False, 'lab': ''}
    
    # Check timetable grid
    found_in_grid = False
    for row in sheet.iter_rows(min_row=1, max_row=200):
        for cell in row:
            if cell.value and 'CS261' in str(cell.value):
                found_in_grid = True
                cs261_results[sheet_name]['grid'] = True
                print(f"{sheet_name}: CS261 FOUND in grid at {cell.coordinate}")
                break
        if found_in_grid:
            break
    
    if not found_in_grid:
        print(f"{sheet_name}: CS261 NOT FOUND in grid")
    
    # Check verification table
    verification_start = None
    for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
        if row and row[0] == "Code":
            verification_start = row_idx
            break
    
    if verification_start:
        found_in_verification = False
        lab_assignment = ''
        for row_idx in range(verification_start + 1, verification_start + 200):
            row = sheet[row_idx]
            if not row[0].value:
                break
            if str(row[0].value).strip() == 'CS261':
                found_in_verification = True
                cs261_results[sheet_name]['verification'] = True
                # Get lab assignment (column 5 = "Assigned Lab")
                if len(row) > 4:
                    lab_assignment = str(row[4].value) if row[4].value else ''
                    cs261_results[sheet_name]['lab'] = lab_assignment
                print(f"{sheet_name}: CS261 FOUND in verification table at row {row_idx}")
                print(f"  Lab assignment: {lab_assignment}")
                break
        
        if not found_in_verification:
            print(f"{sheet_name}: CS261 NOT FOUND in verification table")

print("\n" + "="*80)
print("LAB ASSIGNMENTS CHECK (Sample)")
print("="*80)

# Check lab assignments in a sample sheet
sample_sheet = 'CSE-A Sem1 PreMid'
if sample_sheet in wb.sheetnames:
    sheet = wb[sample_sheet]
    verification_start = None
    for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
        if row and row[0] == "Code":
            verification_start = row_idx
            break
    
    if verification_start:
        print(f"\nChecking {sample_sheet} verification table:")
        courses_with_labs = []
        for row_idx in range(verification_start + 1, verification_start + 50):
            row = sheet[row_idx]
            if not row[0].value:
                break
            course_code = str(row[0].value).strip()
            # Get lab assignment (column 5 = "Assigned Lab")
            if len(row) > 4:
                lab_assignment = str(row[4].value) if row[4].value else ''
                if lab_assignment and lab_assignment != 'None':
                    courses_with_labs.append((course_code, lab_assignment))
        
        if courses_with_labs:
            print(f"Found {len(courses_with_labs)} courses with lab assignments:")
            for course, lab in courses_with_labs[:10]:
                print(f"  {course}: {lab}")
        else:
            print("No lab assignments found in verification table")

print("\n" + "="*80)
print("SUMMARY")
print("="*80)
print(f"CS261 in CSE-A Sem3 PreMid grid: {cs261_results.get('CSE-A Sem3 PreMid', {}).get('grid', False)}")
print(f"CS261 in CSE-A Sem3 PreMid verification: {cs261_results.get('CSE-A Sem3 PreMid', {}).get('verification', False)}")
print(f"CS261 in CSE-B Sem3 PostMid grid: {cs261_results.get('CSE-B Sem3 PostMid', {}).get('grid', False)}")
print(f"CS261 in CSE-B Sem3 PostMid verification: {cs261_results.get('CSE-B Sem3 PostMid', {}).get('verification', False)}")

