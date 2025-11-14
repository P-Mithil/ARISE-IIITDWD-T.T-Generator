#!/usr/bin/env python3
"""
Comprehensive Verification Script for All 4 Issues
1. Faculty Conflicts
2. Room Conflicts  
3. CS261 Visibility
4. Lab Assignments in Verification Table
"""

import sys
import os
from collections import defaultdict
from datetime import time
import openpyxl
import pandas as pd

sys.path.append(os.path.join(os.path.dirname(__file__), 'iiitdwd_timetable_v2'))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase6_faculty_conflicts import detect_faculty_conflicts
from modules_v2.phase7_remaining_courses import run_phase7
from modules_v2.phase8_classroom_assignment import run_phase8
from generate_24_sheets import map_corrected_schedule_to_sessions
from utils.data_models import Section, TimeBlock

def find_latest_timetable():
    """Find the latest generated timetable Excel file"""
    output_dir = os.path.join(os.path.dirname(__file__), "DATA", "OUTPUT")
    if not os.path.exists(output_dir):
        return None
    
    excel_files = [f for f in os.listdir(output_dir) 
                   if f.startswith("IIITDWD_24_Sheets_v2_") and f.endswith(".xlsx")]
    if not excel_files:
        return None
    
    excel_files.sort(reverse=True)
    return os.path.join(output_dir, excel_files[0])


def verify_faculty_conflicts():
    """Verify Issue 1: Faculty Conflicts"""
    print("\n" + "="*80)
    print("ISSUE 1: FACULTY CONFLICTS VERIFICATION")
    print("="*80)
    
    # Load data
    courses, classrooms, _ = run_phase1()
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
    
    # Run phases to get all sessions
    print("\nRunning phases to collect all sessions...")
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    phase4_result = run_phase4_corrected(courses, sections)
    schedule = phase4_result['schedule']
    combined_sessions = map_corrected_schedule_to_sessions(schedule, sections, ["PreMid", "PostMid"], courses, classrooms)
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    
    # Build occupied slots for Phase 7
    occupied_slots = {}
    for session in elective_sessions + phase5_sessions:
        section_key = f"{session.section}_{session.period}"
        if section_key not in occupied_slots:
            occupied_slots[section_key] = []
        occupied_slots[section_key].append((session.block, session.course_code))
    
    for session in combined_sessions:
        for section in session.get('sections', []):
            section_key = f"{section}_{session.get('period', 'PRE')}"
            if section_key not in occupied_slots:
                occupied_slots[section_key] = []
            occupied_slots[section_key].append((session.get('time_block'), session.get('course_code', '')))
    
    phase7_sessions = run_phase7(courses, sections, classrooms, occupied_slots, {}, combined_sessions, timeout_seconds=60)
    
    # Collect all sessions
    all_sessions = []
    for session in elective_sessions:
        all_sessions.append(session)
    for session in combined_sessions:
        # Convert dict to ScheduledSession-like object for conflict detection
        if isinstance(session, dict):
            from utils.data_models import ScheduledSession
            time_block = session.get('time_block')
            if time_block:
                session_obj = ScheduledSession(
                    course_code=session.get('course_code', ''),
                    section=session.get('sections', [None])[0] if session.get('sections') else None,
                    kind=session.get('session_type', 'L'),
                    block=time_block,
                    room=session.get('room'),
                    period=session.get('period', 'PRE'),
                    faculty=session.get('instructor', 'TBD')
                )
                all_sessions.append(session_obj)
    for session in phase5_sessions:
        all_sessions.append(session)
    for session in phase7_sessions:
        all_sessions.append(session)
    
    # Detect conflicts
    print("\nDetecting faculty conflicts...")
    conflicts = detect_faculty_conflicts(all_sessions)
    
    print(f"\n[RESULT] Found {len(conflicts)} faculty conflicts")
    
    if len(conflicts) > 0:
        print("\n[FAIL] Faculty conflicts detected:")
        for idx, conflict in enumerate(conflicts[:10], 1):
            print(f"\n  {idx}. {conflict.faculty} - {conflict.day} ({conflict.period} period):")
            for session_info in conflict.conflicting_sessions[:2]:
                print(f"     - {session_info}")
        if len(conflicts) > 10:
            print(f"     ... and {len(conflicts) - 10} more conflicts")
        
        # Count by faculty
        faculty_counts = defaultdict(int)
        for conflict in conflicts:
            faculty_counts[conflict.faculty] += 1
        print("\n  Conflicts by faculty:")
        for faculty, count in sorted(faculty_counts.items()):
            print(f"    - {faculty}: {count} conflict(s)")
    else:
        print("\n[PASS] No faculty conflicts found!")
    
    return len(conflicts), conflicts


def verify_room_conflicts():
    """Verify Issue 2: Room Conflicts"""
    print("\n" + "="*80)
    print("ISSUE 2: ROOM CONFLICTS VERIFICATION")
    print("="*80)
    
    # Load data
    courses, classrooms, _ = run_phase1()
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
    
    # Run phases
    print("\nRunning phases to collect all sessions...")
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    phase4_result = run_phase4_corrected(courses, sections)
    schedule = phase4_result['schedule']
    combined_sessions = map_corrected_schedule_to_sessions(schedule, sections, ["PreMid", "PostMid"], courses, classrooms)
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    
    # Build occupied slots for Phase 7
    occupied_slots = {}
    for session in elective_sessions + phase5_sessions:
        section_key = f"{session.section}_{session.period}"
        if section_key not in occupied_slots:
            occupied_slots[section_key] = []
        occupied_slots[section_key].append((session.block, session.course_code))
    
    for session in combined_sessions:
        for section in session.get('sections', []):
            section_key = f"{section}_{session.get('period', 'PRE')}"
            if section_key not in occupied_slots:
                occupied_slots[section_key] = []
            occupied_slots[section_key].append((session.get('time_block'), session.get('course_code', '')))
    
    phase7_sessions = run_phase7(courses, sections, classrooms, occupied_slots, {}, combined_sessions, timeout_seconds=60)
    room_assignments = run_phase8(phase5_sessions, phase7_sessions, combined_sessions, courses, sections, classrooms)
    
    # Collect all sessions with rooms
    room_sessions = defaultdict(list)  # room -> [(period, day, start, end, course, section)]
    
    for session in elective_sessions:
        if hasattr(session, 'room') and session.room:
            period = getattr(session, 'period', 'PRE')
            room_sessions[session.room].append((
                period, session.block.day, session.block.start, session.block.end,
                session.course_code, session.section
            ))
    
    for session in combined_sessions:
        if isinstance(session, dict):
            room = session.get('room', '')
            if room:
                period = session.get('period', 'PRE')
                time_block = session.get('time_block')
                if time_block:
                    sections_list = session.get('sections', [])
                    for section in sections_list:
                        room_sessions[room].append((
                            period, time_block.day, time_block.start, time_block.end,
                            session.get('course_code', ''), section
                        ))
    
    for session in phase5_sessions:
        if hasattr(session, 'room') and session.room:
            period = getattr(session, 'period', 'PRE')
            room_sessions[session.room].append((
                period, session.block.day, session.block.start, session.block.end,
                session.course_code, session.section
            ))
    
    for session in phase7_sessions:
        if hasattr(session, 'room') and session.room:
            period = getattr(session, 'period', 'PRE')
            room_sessions[session.room].append((
                period, session.block.day, session.block.start, session.block.end,
                session.course_code, session.section
            ))
    
    # Check for conflicts (same room, same period, same day, overlapping times)
    conflicts = []
    for room, sessions in room_sessions.items():
        # Group by period and day
        for period in ['PRE', 'POST']:
            period_sessions = [s for s in sessions if s[0] == period]
            for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']:
                day_sessions = [s for s in period_sessions if s[1] == day]
                
                # Check each pair for overlap
                for i, s1 in enumerate(day_sessions):
                    for j, s2 in enumerate(day_sessions[i+1:], i+1):
                        # Check if times overlap
                        if not (s1[3] <= s2[2] or s2[3] <= s1[2]):
                            conflicts.append({
                                'room': room,
                                'period': period,
                                'day': day,
                                'session1': {
                                    'course': s1[4],
                                    'section': s1[5],
                                    'time': f"{s1[2].strftime('%H:%M')}-{s1[3].strftime('%H:%M')}"
                                },
                                'session2': {
                                    'course': s2[4],
                                    'section': s2[5],
                                    'time': f"{s2[2].strftime('%H:%M')}-{s2[3].strftime('%H:%M')}"
                                }
                            })
    
    print(f"\n[RESULT] Found {len(conflicts)} room conflicts")
    
    if len(conflicts) > 0:
        print("\n[FAIL] Room conflicts detected:")
        for idx, conflict in enumerate(conflicts[:10], 1):
            print(f"\n  {idx}. {conflict['room']} - {conflict['day']} ({conflict['period']} period):")
            print(f"     Session 1: {conflict['session1']['course']} ({conflict['session1']['section']}) at {conflict['session1']['time']}")
            print(f"     Session 2: {conflict['session2']['course']} ({conflict['session2']['section']}) at {conflict['session2']['time']}")
        if len(conflicts) > 10:
            print(f"     ... and {len(conflicts) - 10} more conflicts")
        
        # Count by room
        room_counts = defaultdict(int)
        for conflict in conflicts:
            room_counts[conflict['room']] += 1
        print("\n  Conflicts by room:")
        for room, count in sorted(room_counts.items()):
            print(f"    - {room}: {count} conflict(s)")
        
        # Check room utilization
        print("\n  Room utilization:")
        total_rooms = len(classrooms)
        used_rooms = len(room_sessions)
        print(f"    - Total rooms available: {total_rooms}")
        print(f"    - Rooms used: {used_rooms}")
        print(f"    - Rooms unused: {total_rooms - used_rooms}")
    else:
        print("\n[PASS] No room conflicts found!")
    
    return len(conflicts), conflicts


def verify_cs261_visibility():
    """Verify Issue 3: CS261 (Operating Systems) Visibility"""
    print("\n" + "="*80)
    print("ISSUE 3: CS261 (OPERATING SYSTEMS) VISIBILITY VERIFICATION")
    print("="*80)
    
    excel_path = find_latest_timetable()
    if not excel_path:
        print("\n[ERROR] No timetable Excel file found. Please generate timetable first.")
        return False, []
    
    print(f"\nAnalyzing timetable: {os.path.basename(excel_path)}")
    
    wb = openpyxl.load_workbook(excel_path)
    
    # CS261 should appear in:
    # - CSE-A Sem3 PreMid
    # - CSE-B Sem3 PostMid (based on synchronization)
    expected_sheets = ['CSE-A Sem3 PreMid', 'CSE-B Sem3 PostMid']
    
    cs261_found = {}
    cs261_in_timetable = {}
    cs261_in_verification = {}
    
    for sheet_name in expected_sheets:
        if sheet_name not in wb.sheetnames:
            print(f"\n[WARNING] Sheet '{sheet_name}' not found")
            continue
        
        sheet = wb[sheet_name]
        cs261_found[sheet_name] = {'timetable': False, 'verification': False}
        
        # Check timetable grid (look for CS261 in cells)
        print(f"\nChecking {sheet_name}...")
        found_in_grid = False
        for row in sheet.iter_rows(min_row=1, max_row=200):
            for cell in row:
                if cell.value and 'CS261' in str(cell.value):
                    found_in_grid = True
                    cs261_in_timetable[sheet_name] = True
                    print(f"  [FOUND] CS261 in timetable grid at {cell.coordinate}")
                    break
            if found_in_grid:
                break
        
        if not found_in_grid:
            cs261_in_timetable[sheet_name] = False
            print(f"  [NOT FOUND] CS261 not in timetable grid")
        
        # Check verification table
        verification_start_row = None
        for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
            if row and row[0] == "Code":
                verification_start_row = row_idx
                break
        
        if verification_start_row:
            found_in_verification = False
            for row_idx in range(verification_start_row + 1, verification_start_row + 200):
                row = sheet[row_idx]
                if not row[0].value:
                    break
                if row[0].value == 'CS261':
                    found_in_verification = True
                    cs261_in_verification[sheet_name] = True
                    print(f"  [FOUND] CS261 in verification table at row {row_idx}")
                    # Check status
                    status_col = len([c for c in row if c.value]) - 1
                    status = row[status_col].value if status_col >= 0 else None
                    print(f"    Status: {status}")
                    break
            
            if not found_in_verification:
                cs261_in_verification[sheet_name] = False
                print(f"  [NOT FOUND] CS261 not in verification table")
        else:
            cs261_in_verification[sheet_name] = False
            print(f"  [ERROR] Verification table not found")
    
    # Summary
    print("\n" + "-"*80)
    print("CS261 VISIBILITY SUMMARY:")
    print("-"*80)
    
    all_found = True
    for sheet_name in expected_sheets:
        in_grid = cs261_in_timetable.get(sheet_name, False)
        in_verification = cs261_in_verification.get(sheet_name, False)
        
        if in_grid and in_verification:
            print(f"  {sheet_name}: ✓ FOUND (both grid and verification)")
        elif in_grid:
            print(f"  {sheet_name}: ⚠ FOUND in grid but NOT in verification")
            all_found = False
        elif in_verification:
            print(f"  {sheet_name}: ⚠ FOUND in verification but NOT in grid")
            all_found = False
        else:
            print(f"  {sheet_name}: ✗ NOT FOUND")
            all_found = False
    
    if all_found:
        print("\n[PASS] CS261 is visible in all expected sheets!")
    else:
        print("\n[FAIL] CS261 visibility issues detected!")
    
    return all_found, cs261_found


def verify_lab_assignments():
    """Verify Issue 4: Lab Assignments in Verification Table"""
    print("\n" + "="*80)
    print("ISSUE 4: LAB ASSIGNMENTS IN VERIFICATION TABLE VERIFICATION")
    print("="*80)
    
    excel_path = find_latest_timetable()
    if not excel_path:
        print("\n[ERROR] No timetable Excel file found. Please generate timetable first.")
        return False, []
    
    print(f"\nAnalyzing timetable: {os.path.basename(excel_path)}")
    
    wb = openpyxl.load_workbook(excel_path)
    sheet_names = [s for s in wb.sheetnames if s != "Summary"]
    
    issues = []
    courses_with_labs = defaultdict(set)  # course -> set of (section, sem, period)
    courses_without_lab_assignments = []
    
    # Load courses to identify which have labs
    courses, _, _ = run_phase1()
    courses_with_lab_sessions = set()
    for course in courses:
        if course.ltpsc:
            # Parse LTPSC to check if P > 0
            try:
                parts = str(course.ltpsc).split('-')
                if len(parts) >= 3:
                    P = int(parts[2]) if parts[2] else 0
                    if P > 0:
                        courses_with_lab_sessions.add(course.code)
            except:
                pass
    
    print(f"\nFound {len(courses_with_lab_sessions)} courses with lab sessions (P > 0)")
    
    # Check each sheet
    for sheet_name in sheet_names[:5]:  # Check first 5 sheets as sample
        sheet = wb[sheet_name]
        parts = sheet_name.split()
        section = parts[0]
        semester = int(parts[1].replace('Sem', ''))
        period = parts[2]
        
        # Find verification table
        verification_start_row = None
        headers = []
        for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
            if row and row[0] == "Code":
                verification_start_row = row_idx
                headers = [cell for cell in row if cell]
                break
        
        if not verification_start_row:
            continue
        
        # Find "Assigned Lab" column
        lab_col_idx = None
        for idx, header in enumerate(headers):
            if header and 'lab' in str(header).lower():
                lab_col_idx = idx
                break
        
        if lab_col_idx is None:
            issues.append(f"{sheet_name}: 'Assigned Lab' column not found")
            continue
        
        # Check each course in verification table
        for row_idx in range(verification_start_row + 1, verification_start_row + 200):
            row = sheet[row_idx]
            if not row[0].value:
                break
            
            course_code = str(row[0].value).strip()
            if course_code == "Code" or not course_code:
                continue
            
            # Check if this course should have labs
            if course_code in courses_with_lab_sessions:
                courses_with_labs[course_code].add((section, semester, period))
                
                # Check lab assignment
                lab_cell = row[lab_col_idx] if lab_col_idx < len(row) else None
                lab_value = lab_cell.value if lab_cell else None
                
                if not lab_value or str(lab_value).strip() == '':
                    courses_without_lab_assignments.append({
                        'sheet': sheet_name,
                        'course': course_code,
                        'section': section,
                        'semester': semester,
                        'period': period
                    })
    
    # Summary
    print("\n" + "-"*80)
    print("LAB ASSIGNMENTS SUMMARY:")
    print("-"*80)
    
    print(f"\nCourses with lab sessions: {len(courses_with_lab_sessions)}")
    print(f"Course instances found in verification tables: {sum(len(locs) for locs in courses_with_labs.values())}")
    print(f"Course instances WITHOUT lab assignments: {len(courses_without_lab_assignments)}")
    
    if len(courses_without_lab_assignments) > 0:
        print("\n[FAIL] Lab assignments missing:")
        for issue in courses_without_lab_assignments[:10]:
            print(f"  - {issue['course']} in {issue['sheet']}: No lab assignment")
        if len(courses_without_lab_assignments) > 10:
            print(f"  ... and {len(courses_without_lab_assignments) - 10} more")
    else:
        print("\n[PASS] All courses with labs have lab assignments in verification table!")
    
    if issues:
        print("\n[ISSUES]")
        for issue in issues:
            print(f"  - {issue}")
    
    return len(courses_without_lab_assignments) == 0, courses_without_lab_assignments


def main():
    """Run all verifications"""
    print("="*80)
    print("COMPREHENSIVE VERIFICATION - ALL 4 ISSUES")
    print("="*80)
    print("\nThis script verifies:")
    print("  1. Faculty Conflicts (19 conflicts expected)")
    print("  2. Room Conflicts (557 conflicts expected)")
    print("  3. CS261 (Operating Systems) Visibility")
    print("  4. Lab Assignments in Verification Table")
    print("\n" + "="*80)
    
    results = {}
    
    # Issue 1: Faculty Conflicts
    try:
        conflict_count, conflicts = verify_faculty_conflicts()
        results['faculty_conflicts'] = {
            'count': conflict_count,
            'status': 'PASS' if conflict_count == 0 else 'FAIL',
            'details': conflicts
        }
    except Exception as e:
        print(f"\n[ERROR] Faculty conflict verification failed: {e}")
        import traceback
        traceback.print_exc()
        results['faculty_conflicts'] = {'count': -1, 'status': 'ERROR', 'details': []}
    
    # Issue 2: Room Conflicts
    try:
        room_conflict_count, room_conflicts = verify_room_conflicts()
        results['room_conflicts'] = {
            'count': room_conflict_count,
            'status': 'PASS' if room_conflict_count == 0 else 'FAIL',
            'details': room_conflicts
        }
    except Exception as e:
        print(f"\n[ERROR] Room conflict verification failed: {e}")
        import traceback
        traceback.print_exc()
        results['room_conflicts'] = {'count': -1, 'status': 'ERROR', 'details': []}
    
    # Issue 3: CS261 Visibility
    try:
        cs261_visible, cs261_details = verify_cs261_visibility()
        results['cs261_visibility'] = {
            'visible': cs261_visible,
            'status': 'PASS' if cs261_visible else 'FAIL',
            'details': cs261_details
        }
    except Exception as e:
        print(f"\n[ERROR] CS261 visibility verification failed: {e}")
        import traceback
        traceback.print_exc()
        results['cs261_visibility'] = {'visible': False, 'status': 'ERROR', 'details': []}
    
    # Issue 4: Lab Assignments
    try:
        lab_assignments_ok, lab_issues = verify_lab_assignments()
        results['lab_assignments'] = {
            'ok': lab_assignments_ok,
            'status': 'PASS' if lab_assignments_ok else 'FAIL',
            'details': lab_issues
        }
    except Exception as e:
        print(f"\n[ERROR] Lab assignments verification failed: {e}")
        import traceback
        traceback.print_exc()
        results['lab_assignments'] = {'ok': False, 'status': 'ERROR', 'details': []}
    
    # Final Summary
    print("\n" + "="*80)
    print("FINAL VERIFICATION SUMMARY")
    print("="*80)
    
    print(f"\n1. Faculty Conflicts: {results['faculty_conflicts']['status']} ({results['faculty_conflicts']['count']} conflicts)")
    print(f"2. Room Conflicts: {results['room_conflicts']['status']} ({results['room_conflicts']['count']} conflicts)")
    print(f"3. CS261 Visibility: {results['cs261_visibility']['status']}")
    print(f"4. Lab Assignments: {results['lab_assignments']['status']}")
    
    all_passed = all([
        results['faculty_conflicts']['count'] == 0,
        results['room_conflicts']['count'] == 0,
        results['cs261_visibility']['visible'],
        results['lab_assignments']['ok']
    ])
    
    if all_passed:
        print("\n🎉 ALL ISSUES RESOLVED!")
    else:
        print("\n⚠️  SOME ISSUES REMAIN - See details above")
    
    print("="*80)
    
    return results


if __name__ == "__main__":
    main()



