"""
Comprehensive Verification Script for All Phases
Verifies all courses are scheduled and checks each phase's rules
"""

import sys
import os
from collections import defaultdict
from datetime import time

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase5_core_courses import run_phase5, calculate_slots_needed
from modules_v2.phase7_remaining_courses import run_phase7
from modules_v2.phase8_classroom_assignment import run_phase8
from generate_24_sheets import map_corrected_schedule_to_sessions
import openpyxl


def verify_all_courses_scheduled(excel_path):
    """Verify all courses appear in verification tables with correct status"""
    print("\n" + "="*80)
    print("VERIFYING ALL COURSES ARE SCHEDULED")
    print("="*80)
    
    if not os.path.exists(excel_path):
        print(f"ERROR: File not found: {excel_path}")
        return False
    
    wb = openpyxl.load_workbook(excel_path)
    sheet_names = [s for s in wb.sheetnames if s != "Summary"]
    
    # Track all courses found
    courses_found = defaultdict(set)  # course_code -> set of (section, semester, period)
    courses_status = defaultdict(dict)  # course_code -> {(section, sem, period): status}
    
    for sheet_name in sheet_names:
        sheet = wb[sheet_name]
        parts = sheet_name.split()
        section = parts[0]
        semester = int(parts[1].replace('Sem', ''))
        period = parts[2]
        
        # Find verification table
        verification_start_row = None
        for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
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
            
            # Get status (last column)
            status = row[-1].value if len(row) > len(headers) - 1 else None
            
            courses_found[course_code].add((section, semester, period))
            courses_status[course_code][(section, semester, period)] = status
    
    # Load all courses from data
    courses, _, sections = run_phase1()
    
    # Check which courses should appear
    expected_courses = defaultdict(set)
    for course in courses:
        if not course.is_elective:
            # Find sections for this course
            for section in sections:
                if section.program == course.department and section.semester == course.semester:
                    expected_courses[course.code].add((section.name, course.semester, 'PreMid'))
                    expected_courses[course.code].add((section.name, course.semester, 'PostMid'))
    
    # Compare found vs expected
    missing_courses = []
    unsatisfied_courses = []
    
    for course_code, expected_locations in expected_courses.items():
        found_locations = courses_found.get(course_code, set())
        
        # Check if course appears in all expected locations
        missing_locations = expected_locations - found_locations
        if missing_locations:
            missing_courses.append((course_code, missing_locations))
        
        # Check status for found courses
        for location in found_locations:
            status = courses_status[course_code].get(location)
            if status and status != 'SATISFIED':
                unsatisfied_courses.append((course_code, location, status))
    
    # Print results
    print(f"\nTotal courses in data: {len(expected_courses)}")
    print(f"Total courses found in verification tables: {len(courses_found)}")
    
    if missing_courses:
        print(f"\n[FAIL] {len(missing_courses)} courses missing from verification tables:")
        for course_code, locations in missing_courses[:10]:
            print(f"  - {course_code}: missing from {len(locations)} locations")
        if len(missing_courses) > 10:
            print(f"  ... and {len(missing_courses) - 10} more")
    else:
        print("\n[PASS] All courses appear in verification tables")
    
    if unsatisfied_courses:
        print(f"\n[FAIL] {len(unsatisfied_courses)} courses with UNSATISFIED status:")
        for course_code, location, status in unsatisfied_courses[:10]:
            section, sem, period = location
            print(f"  - {course_code} ({section} Sem{sem} {period}): {status}")
        if len(unsatisfied_courses) > 10:
            print(f"  ... and {len(unsatisfied_courses) - 10} more")
    else:
        print("\n[PASS] All courses have SATISFIED status")
    
    return len(missing_courses) == 0 and len(unsatisfied_courses) == 0


def verify_phase1_rules():
    """Verify Phase 1: Data Validation Rules"""
    print("\n" + "="*80)
    print("PHASE 1: DATA VALIDATION - RULE VERIFICATION")
    print("="*80)
    
    courses, classrooms, statistics = run_phase1()
    
    # Rule 1: All courses must have valid semester (1, 3, 5)
    invalid_semesters = [c for c in courses if c.semester not in [1, 3, 5]]
    print(f"\n[Rule 1] Valid Semesters (1, 3, 5):")
    if invalid_semesters:
        print(f"  [FAIL] {len(invalid_semesters)} courses with invalid semesters")
        for c in invalid_semesters[:5]:
            print(f"    - {c.code}: semester {c.semester}")
    else:
        print(f"  [PASS] All {len(courses)} courses have valid semesters")
    
    # Rule 2: All courses must have credits
    no_credits = [c for c in courses if not hasattr(c, 'credits') or c.credits == 0]
    print(f"\n[Rule 2] All Courses Have Credits:")
    if no_credits:
        print(f"  [FAIL] {len(no_credits)} courses without credits")
    else:
        print(f"  [PASS] All courses have credits assigned")
    
    # Rule 3: All courses must have instructors
    no_instructors = [c for c in courses if not hasattr(c, 'instructors') or not c.instructors]
    print(f"\n[Rule 3] All Courses Have Instructors:")
    if no_instructors:
        print(f"  [FAIL] {len(no_instructors)} courses without instructors")
    else:
        print(f"  [PASS] All courses have instructors")
    
    return len(invalid_semesters) == 0 and len(no_credits) == 0 and len(no_instructors) == 0


def verify_phase3_rules(courses, sections):
    """Verify Phase 3: Elective Basket Scheduling Rules"""
    print("\n" + "="*80)
    print("PHASE 3: ELECTIVE BASKET SCHEDULING - RULE VERIFICATION")
    print("="*80)
    
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    
    # Rule 1: Elective slots must be synchronized within semester
    print(f"\n[Rule 1] Elective Synchronization Within Semester:")
    sem_elective_sessions = defaultdict(lambda: defaultdict(list))
    
    for session in elective_sessions:
        if hasattr(session, 'section') and hasattr(session, 'period') and hasattr(session, 'block'):
            sem = int(session.section.split('Sem')[1]) if 'Sem' in session.section else 0
            key = (sem, session.period, session.block.day, session.block.start, session.block.end)
            sem_elective_sessions[sem][key].append(session)
    
    all_synced = True
    for sem, time_slots in sem_elective_sessions.items():
        for time_slot, sessions in time_slots.items():
            if len(sessions) < 4:  # Should have 4 sections (CSE-A, CSE-B, DSAI-A, ECE-A)
                print(f"  [FAIL] Sem{sem} {time_slot[1]} - Only {len(sessions)} sessions (expected 4)")
                all_synced = False
            else:
                print(f"  [PASS] Sem{sem} {time_slot[1]} - {len(sessions)} sessions synchronized")
    
    if all_synced:
        print("\n  [PASS] All elective sessions synchronized within semesters")
    else:
        print("\n  [FAIL] Some elective sessions not synchronized")
    
    return all_synced


def verify_phase4_rules_with_sessions(combined_sessions):
    """Verify Phase 4: Combined Class Scheduling Rules (using existing sessions)"""
    print("\n" + "="*80)
    print("PHASE 4: COMBINED CLASS SCHEDULING - RULE VERIFICATION")
    print("="*80)
    
    # Rule 1: Combined courses must use C004
    print(f"\n[Rule 1] Combined Courses Use C004:")
    c004_usage = defaultdict(int)
    non_c004 = []
    
    for session in combined_sessions:
        if isinstance(session, dict):
            course_code = session.get('course_code', '').split('-')[0]
            room = session.get('room', '')
            if room == 'C004':
                c004_usage[course_code] += 1
            else:
                non_c004.append((course_code, room))
        elif hasattr(session, 'course_code') and hasattr(session, 'room'):
            course_code = session.course_code.split('-')[0]
            if session.room == 'C004':
                c004_usage[course_code] += 1
            else:
                non_c004.append((course_code, session.room))
    
    if non_c004:
        print(f"  [FAIL] {len(non_c004)} combined course sessions not using C004:")
        for course_code, room in non_c004[:5]:
            print(f"    - {course_code}: {room}")
    else:
        print(f"  [PASS] All combined course sessions use C004")
        for course_code, count in c004_usage.items():
            print(f"    - {course_code}: {count} sessions in C004")
    
    # Rule 2: No C004 conflicts within same period
    print(f"\n[Rule 2] No C004 Conflicts Within Same Period:")
    period_sessions = defaultdict(list)  # period -> [(day, start, end, course)]
    
    for session in combined_sessions:
        if isinstance(session, dict):
            period = session.get('period', '')
            time_block = session.get('time_block')
            course_code = session.get('course_code', '').split('-')[0]
            if time_block and period:
                period_sessions[period].append((time_block.day, time_block.start, time_block.end, course_code))
        elif hasattr(session, 'period') and hasattr(session, 'block'):
            period = session.period
            course_code = session.course_code.split('-')[0]
            if session.block:
                period_sessions[period].append((session.block.day, session.block.start, session.block.end, course_code))
    
    conflicts = []
    for period, sessions in period_sessions.items():
        for i, (day1, start1, end1, course1) in enumerate(sessions):
            for j, (day2, start2, end2, course2) in enumerate(sessions[i+1:], i+1):
                if day1 == day2:
                    # Check if time ranges overlap
                    if not (end1 <= start2 or end2 <= start1):
                        conflicts.append((period, day1, start1, end1, course1, start2, end2, course2))
    
    if conflicts:
        print(f"  [FAIL] {len(conflicts)} C004 conflicts found:")
        for conflict in conflicts[:5]:
            period, day, s1, e1, c1, s2, e2, c2 = conflict
            print(f"    - {period} {day}: {c1} ({s1}-{e1}) conflicts with {c2} ({s2}-{e2})")
    else:
        print(f"  [PASS] No C004 conflicts within same period")
    
    return len(non_c004) == 0 and len(conflicts) == 0


def verify_phase5_rules(courses, sections, classrooms, elective_sessions, combined_sessions):
    """Verify Phase 5: Core Course Scheduling Rules"""
    print("\n" + "="*80)
    print("PHASE 5: CORE COURSES SCHEDULING - RULE VERIFICATION")
    print("="*80)
    
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    
    # Rule 1: All Phase 5 courses must be scheduled
    print(f"\n[Rule 1] All Phase 5 Courses Scheduled:")
    phase5_courses = [c for c in courses if not c.is_elective and c.credits > 2 and not c.is_combined]
    
    scheduled_courses = set()
    for session in phase5_sessions:
        if hasattr(session, 'course_code'):
            course_code = session.course_code.split('-')[0]
            scheduled_courses.add(course_code)
    
    missing_courses = []
    for course in phase5_courses:
        if course.code not in scheduled_courses:
            missing_courses.append(course.code)
    
    if missing_courses:
        print(f"  [FAIL] {len(missing_courses)} Phase 5 courses not scheduled:")
        for code in missing_courses[:10]:
            print(f"    - {code}")
    else:
        print(f"  [PASS] All {len(phase5_courses)} Phase 5 courses scheduled")
    
    # Rule 2: Phase 5 courses should not use C004
    print(f"\n[Rule 2] Phase 5 Courses Do Not Use C004:")
    c004_usage = []
    for session in phase5_sessions:
        if hasattr(session, 'room') and session.room == 'C004':
            course_code = session.course_code.split('-')[0]
            c004_usage.append(course_code)
    
    if c004_usage:
        print(f"  [FAIL] {len(set(c004_usage))} Phase 5 courses using C004:")
        for code in set(c004_usage)[:5]:
            print(f"    - {code}")
    else:
        print(f"  [PASS] No Phase 5 courses using C004")
    
    return len(missing_courses) == 0 and len(c004_usage) == 0


def verify_phase7_rules(courses, sections, classrooms, combined_sessions):
    """Verify Phase 7: Remaining Course Scheduling Rules"""
    print("\n" + "="*80)
    print("PHASE 7: REMAINING COURSES SCHEDULING - RULE VERIFICATION")
    print("="*80)
    
    phase7_sessions = run_phase7(courses, sections, classrooms, {}, {}, combined_sessions)
    
    # Rule 1: Phase 7 courses should not use C004
    print(f"\n[Rule 1] Phase 7 Courses Do Not Use C004:")
    c004_usage = []
    for session in phase7_sessions:
        if hasattr(session, 'room') and session.room == 'C004':
            course_code = session.course_code.split('-')[0]
            c004_usage.append(course_code)
    
    if c004_usage:
        print(f"  [FAIL] {len(set(c004_usage))} Phase 7 courses using C004:")
        for code in set(c004_usage)[:5]:
            print(f"    - {code}")
    else:
        print(f"  [PASS] No Phase 7 courses using C004")
    
    return len(c004_usage) == 0


def verify_phase8_rules(excel_path, courses, sections, classrooms, elective_sessions, combined_sessions):
    """Verify Phase 8: Room Assignment Rules"""
    print("\n" + "="*80)
    print("PHASE 8: ROOM ASSIGNMENT - RULE VERIFICATION")
    print("="*80)
    
    # Run Phase 8 to get room assignments
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    phase7_sessions = run_phase7(courses, sections, classrooms, {}, {}, combined_sessions)
    room_assignments = run_phase8(phase5_sessions, phase7_sessions, combined_sessions, courses, sections, classrooms)
    
    # Rule 1: Combined courses use C004 (verified in Excel)
    print(f"\n[Rule 1] Combined Courses Use C004:")
    # This is verified in Excel verification below
    
    # Rule 2: Core courses do not use C004
    print(f"\n[Rule 2] Core Courses Do Not Use C004:")
    c004_core = []
    for key, assignment in room_assignments.items():
        course_code, section, period = key
        if assignment.get('classroom') == 'C004':
            # Check if it's a combined course
            is_combined = False
            for session in combined_sessions:
                if isinstance(session, dict):
                    session_course = session.get('course_code', '').split('-')[0]
                    if session_course == course_code:
                        is_combined = True
                        break
                elif hasattr(session, 'course_code'):
                    if session.course_code.split('-')[0] == course_code:
                        is_combined = True
                        break
            
            if not is_combined:
                c004_core.append((course_code, section, period))
    
    if c004_core:
        print(f"  [FAIL] {len(c004_core)} core course assignments using C004:")
        for course_code, section, period in c004_core[:5]:
            print(f"    - {course_code} ({section}, {period})")
    else:
        print(f"  [PASS] No core courses assigned to C004")
    
    # Rule 3: Practical courses have 2 labs assigned
    print(f"\n[Rule 3] Practical Courses Have 2 Labs Assigned:")
    practical_courses = {}
    for course in courses:
        if course.ltpsc:
            parts = course.ltpsc.split('-')
            if len(parts) >= 3:
                try:
                    p_value = int(parts[2])
                    if p_value > 0:
                        practical_courses[course.code] = p_value
                except:
                    pass
    
    lab_issues = []
    for key, assignment in room_assignments.items():
        course_code, section, period = key
        if course_code in practical_courses:
            labs = assignment.get('labs', [])
            if len(labs) < 2:
                lab_issues.append((course_code, section, period, len(labs)))
    
    if lab_issues:
        print(f"  [FAIL] {len(lab_issues)} practical courses with less than 2 labs:")
        for course_code, section, period, lab_count in lab_issues[:10]:
            print(f"    - {course_code} ({section}, {period}): {lab_count} labs")
    else:
        print(f"  [PASS] All practical courses have 2 labs assigned")
    
    # Rule 4: Verify in Excel file
    if excel_path and os.path.exists(excel_path):
        print(f"\n[Rule 4] Verify Room Assignments in Excel:")
        wb = openpyxl.load_workbook(excel_path)
        sheet_names = [s for s in wb.sheetnames if s != "Summary"]
        
        combined_courses = {'MA161', 'MA162', 'DS161', 'EC161', 'MA261', 'MA262', 'CS261', 'HS101'}
        excel_issues = []
        
        for sheet_name in sheet_names:
            sheet = wb[sheet_name]
            parts = sheet_name.split()
            section = parts[0]
            semester = int(parts[1].replace('Sem', ''))
            period = parts[2]
            
            # Find verification table
            verification_start_row = None
            for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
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
                
                # Check combined courses
                if course_code in combined_courses:
                    if classroom != 'C004':
                        excel_issues.append(f"Combined course {course_code} in {sheet_name} has {classroom} instead of C004")
                else:
                    # Core course - should NOT have C004
                    if classroom == 'C004':
                        excel_issues.append(f"Core course {course_code} in {sheet_name} has C004")
                
                # Check lab assignments for practical courses
                if course_code in practical_courses:
                    if not lab:
                        excel_issues.append(f"Practical course {course_code} in {sheet_name} has no labs assigned")
                    else:
                        lab_count = len(str(lab).split(','))
                        if lab_count < 2:
                            excel_issues.append(f"Practical course {course_code} in {sheet_name} has only {lab_count} lab(s)")
        
        if excel_issues:
            print(f"  [FAIL] {len(excel_issues)} issues found in Excel:")
            for issue in excel_issues[:10]:
                print(f"    - {issue}")
        else:
            print(f"  [PASS] All room assignments correct in Excel")
    
    return len(c004_core) == 0 and len(lab_issues) == 0 and (not excel_issues if 'excel_issues' in locals() else True)


def main():
    """Run all verifications"""
    print("="*80)
    print("COMPREHENSIVE VERIFICATION - ALL PHASES")
    print("="*80)
    
    # Find latest Excel file
    output_dir = "DATA/OUTPUT"
    if not os.path.exists(output_dir):
        print(f"ERROR: Output directory not found: {output_dir}")
        return
    
    excel_files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2_") and f.endswith(".xlsx")]
    if not excel_files:
        print("ERROR: No Excel files found in output directory")
        return
    
    excel_files.sort(reverse=True)
    latest_file = os.path.join(output_dir, excel_files[0])
    
    print(f"\nUsing Excel file: {latest_file}")
    
    # Run all verifications
    results = {}
    
    # Phase 1
    results['phase1'] = verify_phase1_rules()
    courses, classrooms, _ = run_phase1()
    
    # Get sections
    from utils.data_models import Section
    sections = []
    for dept in ["CSE", "DSAI", "ECE"]:
        for sem in [1, 3, 5]:
            if dept == "CSE":
                sections.extend([
                    Section(dept, 1, "A", sem, 30),
                    Section(dept, 1, "B", sem, 30)
                ])
            else:
                sections.append(Section(dept, 2, "A", sem, 30))
    
    # Phase 3
    results['phase3'] = verify_phase3_rules(courses, sections)
    
    # Phase 4
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    phase4_schedule = run_phase4_corrected(courses, sections, classrooms)
    combined_sessions = map_corrected_schedule_to_sessions(phase4_schedule, sections, ['PRE', 'POST'], courses, classrooms)
    results['phase4'] = verify_phase4_rules_with_sessions(combined_sessions)
    
    # Phase 5
    results['phase5'] = verify_phase5_rules(courses, sections, classrooms, elective_sessions, combined_sessions)
    
    # Phase 7
    results['phase7'] = verify_phase7_rules(courses, sections, classrooms, combined_sessions)
    
    # Phase 8
    results['phase8'] = verify_phase8_rules(latest_file, courses, sections, classrooms, elective_sessions, combined_sessions)
    
    # All courses scheduled
    results['all_courses'] = verify_all_courses_scheduled(latest_file)
    
    # Summary
    print("\n" + "="*80)
    print("VERIFICATION SUMMARY")
    print("="*80)
    print(f"Phase 1 (Data Validation): {'PASS' if results['phase1'] else 'FAIL'}")
    print(f"Phase 3 (Elective Baskets): {'PASS' if results['phase3'] else 'FAIL'}")
    print(f"Phase 4 (Combined Classes): {'PASS' if results['phase4'] else 'FAIL'}")
    print(f"Phase 5 (Core Courses): {'PASS' if results['phase5'] else 'FAIL'}")
    print(f"Phase 7 (Remaining Courses): {'PASS' if results['phase7'] else 'FAIL'}")
    print(f"Phase 8 (Room Assignments): {'PASS' if results['phase8'] else 'FAIL'}")
    print(f"All Courses Scheduled: {'PASS' if results['all_courses'] else 'FAIL'}")
    
    all_passed = all(results.values())
    print(f"\nOverall Status: {'ALL CHECKS PASSED' if all_passed else 'SOME CHECKS FAILED'}")
    print("="*80)


if __name__ == "__main__":
    main()

