"""
Verify Phase 8 room assignments in the generated Excel file
"""

import pandas as pd
import openpyxl
import sys
import os
from collections import defaultdict

def verify_phase8_assignments(excel_path):
    """Verify Phase 8 room assignments"""
    print("=" * 80)
    print("PHASE 8 ROOM ASSIGNMENT VERIFICATION")
    print("=" * 80)
    print()
    
    if not os.path.exists(excel_path):
        print(f"ERROR: File not found: {excel_path}")
        return
    
    wb = openpyxl.load_workbook(excel_path)
    
    # Get all sheet names (excluding Summary)
    sheet_names = [s for s in wb.sheetnames if s != "Summary"]
    
    # Combined courses (should have C004)
    combined_courses = {'MA161', 'MA162', 'DS161', 'EC161', 'MA261', 'MA262', 'CS261', 'HS101'}
    
    # Track room assignments
    room_assignments_by_course = defaultdict(set)
    c004_usage = defaultdict(list)
    core_course_rooms = defaultdict(set)
    lab_assignments = defaultdict(set)
    conflicts = []
    
    print("Checking room assignments in verification tables...")
    print()
    
    for sheet_name in sheet_names:
        sheet = wb[sheet_name]
        
        # Parse sheet name: "CSE-A Sem1 PreMid"
        parts = sheet_name.split()
        section = parts[0]  # CSE-A
        semester = int(parts[1].replace('Sem', ''))  # 1
        period = parts[2]  # PreMid
        
        # Find verification table (starts with "Code" header)
        verification_start_row = None
        for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=50, values_only=True), 1):
            if row and row[0] == "Code":
                verification_start_row = row_idx
                break
        
        if not verification_start_row:
            continue
        
        # Read verification table
        headers = []
        for row_idx in range(verification_start_row, verification_start_row + 200):
            row = sheet[row_idx]
            if row_idx == verification_start_row:
                headers = [cell.value for cell in row if cell.value]
                continue
            
            if not row[0].value:
                break
            
            course_code = row[0].value
            if not course_code or course_code == "Code":
                continue
            
            # Get room assignment columns
            assigned_lab_idx = None
            assigned_classroom_idx = None
            
            for idx, header in enumerate(headers):
                if header == "Assigned Lab":
                    assigned_lab_idx = idx
                elif header == "Assigned Classroom":
                    assigned_classroom_idx = idx
            
            if assigned_classroom_idx is None:
                continue
            
            classroom = row[assigned_classroom_idx].value if assigned_classroom_idx < len(row) else None
            lab = row[assigned_lab_idx].value if assigned_lab_idx and assigned_lab_idx < len(row) else None
            
            if not classroom:
                continue
            
            course_key = (course_code, section, semester, period)
            room_assignments_by_course[course_code].add(classroom)
            
            # Check combined courses
            if course_code in combined_courses:
                if classroom != 'C004':
                    conflicts.append(f"WARNING: Combined course {course_code} in {sheet_name} has room {classroom} instead of C004")
                else:
                    c004_usage[course_code].append((section, semester, period))
            else:
                # Core course - should NOT have C004
                if classroom == 'C004':
                    conflicts.append(f"ERROR: Core course {course_code} in {sheet_name} has C004 (should not use C004)")
                else:
                    core_course_rooms[course_code].add(classroom)
            
            # Check lab assignments
            if lab:
                lab_assignments[course_code].add(lab)
    
    # Print results
    print("=" * 80)
    print("VERIFICATION RESULTS")
    print("=" * 80)
    print()
    
    print(f"Total courses checked: {len(room_assignments_by_course)}")
    print()
    
    # Check C004 usage
    print("C004 Usage (Combined Courses):")
    for course in combined_courses:
        if course in c004_usage:
            count = len(c004_usage[course])
            print(f"  {course}: {count} assignments (all should be C004)")
        else:
            print(f"  {course}: Not found in verification tables")
    print()
    
    # Check core course rooms
    print("Core Course Room Assignments:")
    core_with_rooms = {k: v for k, v in core_course_rooms.items() if k not in combined_courses}
    print(f"  Total core courses with room assignments: {len(core_with_rooms)}")
    
    # Show sample room assignments
    sample_count = 0
    for course, rooms in list(core_with_rooms.items())[:10]:
        rooms_str = ', '.join(sorted(rooms))
        print(f"  {course}: {rooms_str}")
        sample_count += 1
    if len(core_with_rooms) > sample_count:
        print(f"  ... and {len(core_with_rooms) - sample_count} more")
    print()
    
    # Check lab assignments
    print("Lab Assignments:")
    labs_with_courses = {k: v for k, v in lab_assignments.items() if v}
    print(f"  Total courses with lab assignments: {len(labs_with_courses)}")
    
    # Check for multi-lab assignments
    multi_lab_courses = {k: v for k, v in labs_with_courses.items() if len(v) > 1}
    if multi_lab_courses:
        print(f"  Courses with multiple labs (enrollment > 40): {len(multi_lab_courses)}")
        for course, labs in multi_lab_courses.items():
            labs_str = ', '.join(sorted(labs))
            print(f"    {course}: {labs_str}")
    else:
        print("  No courses with multiple labs (all enrollments <= 40)")
    print()
    
    # Check conflicts
    print("Conflicts and Issues:")
    if conflicts:
        for conflict in conflicts:
            print(f"  {conflict}")
    else:
        print("  No conflicts found!")
    print()
    
    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    combined_correct = all(course in c004_usage for course in combined_courses if course in room_assignments_by_course)
    core_correct = all(room != 'C004' for rooms in core_course_rooms.values() for room in rooms)
    no_conflicts = len(conflicts) == 0
    
    print(f"[OK] Combined courses using C004: {'PASS' if combined_correct else 'FAIL'}")
    print(f"[OK] Core courses NOT using C004: {'PASS' if core_correct else 'FAIL'}")
    print(f"[OK] No conflicts: {'PASS' if no_conflicts else 'FAIL'}")
    print(f"[OK] Room assignments present: {'PASS' if len(core_with_rooms) > 0 else 'FAIL'}")
    print()
    
    if combined_correct and core_correct and no_conflicts and len(core_with_rooms) > 0:
        print("PHASE 8 VERIFICATION: ALL CHECKS PASSED!")
    else:
        print("PHASE 8 VERIFICATION: SOME ISSUES FOUND")
    print("=" * 80)

if __name__ == "__main__":
    # Find the most recent Excel file
    output_dir = "DATA/OUTPUT"
    if not os.path.exists(output_dir):
        print(f"ERROR: Output directory not found: {output_dir}")
        sys.exit(1)
    
    excel_files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2_") and f.endswith(".xlsx")]
    if not excel_files:
        print("ERROR: No Excel files found in output directory")
        sys.exit(1)
    
    # Get most recent file
    excel_files.sort(reverse=True)
    latest_file = os.path.join(output_dir, excel_files[0])
    
    print(f"Verifying: {latest_file}")
    print()
    
    verify_phase8_assignments(latest_file)

