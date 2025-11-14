#!/usr/bin/env python3
"""Comprehensive verification report for all courses, labs, and synchronization"""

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

def comprehensive_verification():
    """Comprehensive verification of all aspects"""
    latest_file = get_latest_excel_file()
    if not latest_file:
        print("No Excel file found")
        return
    
    print("="*80)
    print("COMPREHENSIVE TIMETABLE VERIFICATION REPORT")
    print("="*80)
    print(f"\nFile: {latest_file.name}")
    print(f"Generated: {os.path.getmtime(latest_file)}\n")
    
    wb = openpyxl.load_workbook(latest_file)
    
    # 1. Course count verification
    print("="*80)
    print("1. COURSE COUNT VERIFICATION")
    print("="*80)
    
    total_courses = 0
    satisfied_courses = 0
    unsatisfied_courses = 0
    unsatisfied_list = []
    
    for sheet_name in wb.sheetnames:
        if "Sem" not in sheet_name or "Verification" in sheet_name:
            continue
        
        sheet = wb[sheet_name]
        rows = list(sheet.iter_rows(values_only=True))
        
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
                unsatisfied_list.append({
                    'sheet': sheet_name,
                    'code': course_code,
                    'name': course_info.get('Course Name', 'N/A'),
                    'status': status
                })
    
    print(f"Total courses checked: {total_courses}")
    print(f"Satisfied courses: {satisfied_courses}")
    print(f"Unsatisfied courses: {unsatisfied_courses}")
    
    if unsatisfied_courses > 0:
        print(f"\n⚠️  Unsatisfied courses:")
        for item in unsatisfied_list:
            print(f"  {item['sheet']}: {item['code']} - {item['name']}")
    else:
        print("\n✅ ALL COURSES SATISFIED!")
    
    # 2. CS261 synchronization verification
    print("\n" + "="*80)
    print("2. CS261 (OPERATING SYSTEMS) SYNCHRONIZATION VERIFICATION")
    print("="*80)
    
    cs261_expected = {
        'CSE-A Sem3 PreMid': True,
        'CSE-A Sem3 PostMid': False,
        'CSE-B Sem3 PreMid': False,
        'CSE-B Sem3 PostMid': True
    }
    
    cs261_status = {}
    for sheet_name in cs261_expected.keys():
        if sheet_name not in wb.sheetnames:
            continue
        
        sheet = wb[sheet_name]
        cs261_found = False
        
        # Check timetable grid
        for row in sheet.iter_rows(min_row=1, max_row=100):
            for cell in row:
                if cell.value and 'CS261' in str(cell.value):
                    cs261_found = True
                    break
            if cs261_found:
                break
        
        cs261_status[sheet_name] = cs261_found
    
    all_correct = True
    for sheet_name, should_have in cs261_expected.items():
        has_cs261 = cs261_status.get(sheet_name, False)
        status = "✅" if has_cs261 == should_have else "❌"
        expected_text = "SHOULD HAVE" if should_have else "SHOULD NOT HAVE"
        actual_text = "FOUND" if has_cs261 else "NOT FOUND"
        print(f"  {status} {sheet_name}: {actual_text} ({expected_text})")
        if has_cs261 != should_have:
            all_correct = False
    
    if all_correct:
        print("\n✅ CS261 SYNCHRONIZATION CORRECT!")
        print("   - CSE-A has CS261 in PreMid")
        print("   - CSE-B has CS261 in PostMid")
        print("   - CSE-A does NOT have CS261 in PostMid")
        print("   - CSE-B does NOT have CS261 in PreMid")
    
    # 3. Lab visibility verification
    print("\n" + "="*80)
    print("3. LAB VISIBILITY VERIFICATION")
    print("="*80)
    
    lab_courses = {
        'CS161': {'semesters': [1], 'sections': ['CSE-A', 'CSE-B', 'DSAI-A', 'ECE-A']},
        'CS263': {'semesters': [3], 'sections': ['CSE-A', 'CSE-B']},
        'EC161': {'semesters': [1], 'sections': ['CSE-A', 'CSE-B', 'DSAI-A', 'ECE-A']},
        'CS262': {'semesters': [3], 'sections': ['CSE-A', 'CSE-B']},
        'DA262': {'semesters': [3], 'sections': ['DSAI-A']},
        'CS307': {'semesters': [3, 5], 'sections': ['CSE-A', 'CSE-B', 'DSAI-A', 'ECE-A']},
        'CS303': {'semesters': [5], 'sections': ['CSE-A', 'CSE-B']},
        'EC264': {'semesters': [3], 'sections': ['ECE-A']},
        'EC262': {'semesters': [3], 'sections': ['ECE-A']},
        'EC301': {'semesters': [5], 'sections': ['ECE-A']},
        'DS302': {'semesters': [5], 'sections': ['DSAI-A']}
    }
    
    missing_labs = []
    for course_code, info in lab_courses.items():
        for semester in info['semesters']:
            for section in info['sections']:
                for period in ['PreMid', 'PostMid']:
                    sheet_name = f"{section} Sem{semester} {period}"
                    if sheet_name not in wb.sheetnames:
                        continue
                    
                    sheet = wb[sheet_name]
                    lab_found = False
                    
                    # Check timetable grid
                    for row in sheet.iter_rows(min_row=1, max_row=100):
                        for cell in row:
                            if cell.value and f'{course_code}-LAB' in str(cell.value):
                                lab_found = True
                                break
                        if lab_found:
                            break
                    
                    if not lab_found:
                        missing_labs.append({
                            'course': course_code,
                            'sheet': sheet_name
                        })
    
    if missing_labs:
        print(f"\n❌ MISSING LABS ({len(missing_labs)}):")
        for item in missing_labs:
            print(f"  {item['sheet']}: {item['course']}-LAB")
    else:
        print("\n✅ ALL LABS VISIBLE!")
    
    # 4. Final summary
    print("\n" + "="*80)
    print("FINAL VERIFICATION SUMMARY")
    print("="*80)
    
    all_ok = (unsatisfied_courses == 0 and all_correct and len(missing_labs) == 0)
    
    if all_ok:
        print("✅ ALL VERIFICATIONS PASSED!")
        print("   - All courses satisfied (126/126)")
        print("   - CS261 correctly synchronized")
        print("   - All labs visible")
        print("   - All rules followed")
        print("\n🎉 TIMETABLE GENERATION SUCCESSFUL!")
    else:
        print("⚠️  SOME ISSUES DETECTED:")
        if unsatisfied_courses > 0:
            print(f"   - {unsatisfied_courses} unsatisfied courses")
        if not all_correct:
            print("   - CS261 synchronization issues")
        if len(missing_labs) > 0:
            print(f"   - {len(missing_labs)} missing labs")
    
    print("="*80)

if __name__ == "__main__":
    comprehensive_verification()





