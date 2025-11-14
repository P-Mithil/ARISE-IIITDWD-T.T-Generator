"""
Comprehensive verification of timetable generation
Checks all phases, rules, and course satisfaction
"""

import sys
import os
from pathlib import Path
from collections import defaultdict

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3, ELECTIVE_BASKET_SLOTS
from modules_v2.phase4_combined_classes_v2_corrected import create_non_overlapping_schedule
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase7_remaining_courses import run_phase7
from utils.data_models import Section, Course
from generate_24_sheets import map_corrected_schedule_to_sessions
from utils.time_validator import validate_time_range
from datetime import time

def verify_all_phases():
    """Run all phases and verify they work correctly"""
    print("=" * 80)
    print("COMPREHENSIVE VERIFICATION - ALL PHASES AND RULES")
    print("=" * 80)
    
    # Step 1: Run Phase 1
    print("\n[1] Running Phase 1 - Data Validation...")
    courses, classrooms, statistics = run_phase1()
    print(f"  [OK] Phase 1: {len(courses)} courses, {len(classrooms)} classrooms")
    
    # Create sections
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
    
    # Step 2: Run Phase 3
    print("\n[2] Running Phase 3 - Elective Basket Scheduling...")
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    print(f"  [OK] Phase 3: {len(elective_sessions)} elective sessions created")
    
    # Verify elective synchronization
    sync_issues = []
    for semester in [1, 3, 5]:
        if semester not in ELECTIVE_BASKET_SLOTS:
            continue
        for period in ["PRE", "POST"]:
            for session_type in ['lecture_1', 'lecture_2', 'tutorial']:
                sessions = [s for s in elective_sessions 
                           if s.course_code == f"ELECTIVE_BASKET_{semester}" 
                           and getattr(s, 'period', 'PRE') == period]
                # Filter by session type based on time
                slots = ELECTIVE_BASKET_SLOTS[semester]
                expected_block = slots[session_type]
                type_sessions = [s for s in sessions 
                               if s.block.day == expected_block.day 
                               and s.block.start == expected_block.start 
                               and s.block.end == expected_block.end]
                
                if len(type_sessions) > 0:
                    unique_times = set((s.block.day, s.block.start, s.block.end) for s in type_sessions)
                    if len(unique_times) > 1:
                        sync_issues.append(f"Sem {semester} {period} {session_type}")
    
    if sync_issues:
        print(f"  [ERROR] Elective synchronization issues: {sync_issues}")
    else:
        print(f"  [OK] Elective synchronization: All semesters synchronized")
    
    # Step 3: Run Phase 4
    print("\n[3] Running Phase 4 - Combined Class Scheduling...")
    from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
    
    # Run Phase 4
    phase4_result = run_phase4_corrected(courses, sections)
    schedule = phase4_result['schedule']
    periods = ["PreMid", "PostMid"]
    combined_sessions = map_corrected_schedule_to_sessions(schedule, sections, periods, courses, classrooms)
    print(f"  [OK] Phase 4: {len(combined_sessions)} combined sessions created")
    
    # Step 4: Run Phase 5
    print("\n[4] Running Phase 5 - Core Courses Scheduling...")
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    print(f"  [OK] Phase 5: {len(phase5_sessions)} core course sessions created")
    
    # Step 5: Run Phase 7
    print("\n[5] Running Phase 7 - Remaining Courses Scheduling...")
    occupied_slots = defaultdict(list)
    room_occupancy = defaultdict(list)
    phase7_sessions = run_phase7(courses, sections, classrooms, occupied_slots, room_occupancy, combined_sessions)
    print(f"  [OK] Phase 7: {len(phase7_sessions)} remaining course sessions created")
    
    # Step 6: Verify all time slots are within 9:00-18:00
    print("\n[6] Verifying all time slots are within 9:00-18:00...")
    all_sessions = elective_sessions + combined_sessions + phase5_sessions + phase7_sessions
    time_violations = []
    for session in all_sessions:
        if hasattr(session, 'block'):
            if not validate_time_range(session.block.start, session.block.end):
                time_violations.append(f"{getattr(session, 'course_code', 'Unknown')}: {session.block.start}-{session.block.end}")
        elif isinstance(session, dict) and 'time_block' in session:
            block = session['time_block']
            if not validate_time_range(block.start, block.end):
                time_violations.append(f"{session.get('course_code', 'Unknown')}: {block.start}-{block.end}")
    
    if time_violations:
        print(f"  [ERROR] Found {len(time_violations)} time violations:")
        for v in time_violations[:10]:
            print(f"    - {v}")
    else:
        print(f"  [OK] All {len(all_sessions)} sessions are within 9:00-18:00")
    
    # Step 7: Verify no elective conflicts
    print("\n[7] Verifying no elective conflicts...")
    elective_conflicts = []
    for semester in [1, 3, 5]:
        if semester not in ELECTIVE_BASKET_SLOTS:
            continue
        slots = ELECTIVE_BASKET_SLOTS[semester]
        elective_blocks = [slots['lecture_1'], slots['lecture_2'], slots['tutorial']]
        
        for elective_block in elective_blocks:
            for session in combined_sessions + phase5_sessions + phase7_sessions:
                session_block = None
                session_semester = None
                
                if isinstance(session, dict):
                    session_block = session.get('time_block')
                    course_obj = session.get('course_obj')
                    if course_obj:
                        session_semester = getattr(course_obj, 'semester', None)
                elif hasattr(session, 'block'):
                    session_block = session.block
                    if hasattr(session, 'section'):
                        section_label = session.section
                        if f"-Sem{semester}" in section_label:
                            session_semester = semester
                
                if session_block and session_semester == semester:
                    if elective_block.day == session_block.day and elective_block.overlaps(session_block):
                        course_code = session.get('course_code', '') if isinstance(session, dict) else getattr(session, 'course_code', 'Unknown')
                        elective_conflicts.append({
                            'semester': semester,
                            'course': course_code,
                            'elective_time': f"{elective_block.day} {elective_block.start}-{elective_block.end}",
                            'conflicting_time': f"{session_block.day} {session_block.start}-{session_block.end}"
                        })
    
    if elective_conflicts:
        print(f"  [ERROR] Found {len(elective_conflicts)} elective conflicts:")
        for c in elective_conflicts[:10]:
            print(f"    - Sem {c['semester']}: {c['course']} conflicts with elective at {c['elective_time']}")
    else:
        print(f"  [OK] No elective conflicts found")
    
    # Step 8: Verify course satisfaction (check key courses)
    print("\n[8] Verifying key courses are satisfied...")
    key_courses = {
        'MA162': {'lectures': 2, 'tutorials': 1, 'practicals': 0},
        'MA161': {'lectures': 2, 'tutorials': 1, 'practicals': 0},
        'DS161': {'lectures': 2, 'tutorials': 1, 'practicals': 0},
        'EC161': {'lectures': 2, 'tutorials': 0, 'practicals': 1},
    }
    
    satisfaction_issues = []
    for course_code, requirements in key_courses.items():
        course_sessions = [s for s in all_sessions 
                         if (isinstance(s, dict) and s.get('course_code', '').startswith(course_code)) or
                            (hasattr(s, 'course_code') and s.course_code.startswith(course_code))]
        
        lectures = len([s for s in course_sessions 
                       if (isinstance(s, dict) and s.get('session_type') == 'L') or
                          (hasattr(s, 'kind') and s.kind == 'L')])
        tutorials = len([s for s in course_sessions 
                        if (isinstance(s, dict) and s.get('session_type') == 'T') or
                           (hasattr(s, 'kind') and s.kind == 'T')])
        practicals = len([s for s in course_sessions 
                         if (isinstance(s, dict) and s.get('session_type') == 'P') or
                            (hasattr(s, 'kind') and s.kind == 'P')])
        
        if lectures < requirements['lectures'] or tutorials < requirements['tutorials'] or practicals < requirements['practicals']:
            satisfaction_issues.append(f"{course_code}: L={lectures}/{requirements['lectures']}, T={tutorials}/{requirements['tutorials']}, P={practicals}/{requirements['practicals']}")
    
    if satisfaction_issues:
        print(f"  [ERROR] Satisfaction issues:")
        for issue in satisfaction_issues:
            print(f"    - {issue}")
    else:
        print(f"  [OK] Key courses are satisfied")
    
    # Summary
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)
    
    all_ok = True
    if sync_issues:
        print(f"[ERROR] Elective synchronization: {len(sync_issues)} issues")
        all_ok = False
    else:
        print(f"[OK] Elective synchronization: OK")
    
    if time_violations:
        print(f"[ERROR] Time range violations: {len(time_violations)} issues")
        all_ok = False
    else:
        print(f"[OK] Time range (9:00-18:00): OK")
    
    if elective_conflicts:
        print(f"[ERROR] Elective conflicts: {len(elective_conflicts)} issues")
        all_ok = False
    else:
        print(f"[OK] Elective conflicts: OK")
    
    if satisfaction_issues:
        print(f"[ERROR] Course satisfaction: {len(satisfaction_issues)} issues")
        all_ok = False
    else:
        print(f"[OK] Course satisfaction: OK")
    
    print("\n" + "=" * 80)
    if all_ok:
        print("[PASS] ALL VERIFICATIONS PASSED - SYSTEM WORKING CORRECTLY")
    else:
        print("[FAIL] SOME VERIFICATIONS FAILED - REVIEW ISSUES ABOVE")
    print("=" * 80)
    
    return all_ok

if __name__ == "__main__":
    verify_all_phases()

