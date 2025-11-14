#!/usr/bin/env python3
"""
Direct verification of Phase 5 scheduling rules by running the generation process
and checking the sessions in memory.
"""

import sys
import os
from collections import defaultdict
from typing import List, Dict

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from generate_24_sheets import generate_24_sheets

def verify_one_day_one_session(sessions: List) -> Dict[str, List[str]]:
    """Verify one-day-one-session rule"""
    violations = defaultdict(list)
    
    # Group sessions by section and day
    section_day_sessions = defaultdict(list)
    
    for session in sessions:
        if hasattr(session, 'section') and hasattr(session, 'block'):
            key = f"{session.section}_{session.block.day}"
            section_day_sessions[key].append(session)
    
    # Check for violations
    for key, day_sessions in section_day_sessions.items():
        if len(day_sessions) > 1:
            violations[key] = [f"{s.course_code} ({s.period})" for s in day_sessions]
    
    return violations

def verify_faculty_conflicts(sessions: List) -> List[Dict]:
    """Verify faculty conflicts"""
    conflicts = []
    
    # Group sessions by faculty and time
    faculty_schedule = defaultdict(lambda: defaultdict(list))
    
    for session in sessions:
        if not hasattr(session, 'faculty') or not session.faculty:
            continue
        if session.faculty in ['TBD', 'Various', '']:
            continue
        
        time_key = f"{session.block.day}_{session.block.start}_{session.block.end}"
        faculty_schedule[session.faculty][time_key].append(session)
    
    # Find conflicts
    for faculty, time_slots in faculty_schedule.items():
        for time_key, sessions_at_time in time_slots.items():
            if len(sessions_at_time) > 1:
                # Check if different courses/sections
                unique_sessions = set(f"{s.course_code}_{s.section}_{s.period}" for s in sessions_at_time)
                if len(unique_sessions) > 1:
                    conflicts.append({
                        'faculty': faculty,
                        'time': time_key,
                        'sessions': [f"{s.course_code} ({s.section}-{s.period})" for s in sessions_at_time]
                    })
    
    return conflicts

def verify_lab_faculty(sessions: List) -> List[str]:
    """Verify lab sessions don't have faculty"""
    lab_sessions_with_faculty = []
    
    for session in sessions:
        if hasattr(session, 'kind') and session.kind == 'P':
            if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various', '']:
                lab_sessions_with_faculty.append(f"{session.course_code} ({session.section}) - Faculty: {session.faculty}")
    
    return lab_sessions_with_faculty

def main():
    print("=== PHASE 5 SCHEDULING RULES VERIFICATION ===\n")
    
    try:
        print("Generating timetable to get sessions in memory...")
        # This will run the full generation process
        output_file = generate_24_sheets()
        print(f"Generated: {output_file}\n")
        
        # Now we need to get the sessions from the generation process
        # Let's import and run the phases directly
        from modules_v2.phase1_data_validation import run_phase1
        from modules_v2.phase3_elective_baskets_v2 import run_phase3
        from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
        from modules_v2.phase5_core_courses import run_phase5
        from utils.data_loader import load_courses, load_sections, load_classrooms
        
        print("Loading data...")
        courses = load_courses()
        sections = load_sections()
        classrooms = load_classrooms()
        
        print("Running phases...")
        phase1_result = run_phase1(courses, sections, classrooms)
        elective_sessions = run_phase3(courses, sections)[1]
        phase4_result = run_phase4_corrected(courses, sections)
        combined_sessions = []  # We'll skip combined for now
        phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
        
        print(f"Loaded {len(phase5_sessions)} Phase 5 sessions\n")
        
        # Verify one-day-one-session rule
        print("=== VERIFYING ONE-DAY-ONE-SESSION RULE ===")
        violations = verify_one_day_one_session(phase5_sessions)
        
        if violations:
            print(f"[FAIL] Found {len(violations)} violations of one-day-one-session rule:")
            for key, courses in violations.items():
                print(f"  {key}: {', '.join(courses)}")
        else:
            print("[OK] One-day-one-session rule: PASS")
        print()
        
        # Verify faculty conflicts
        print("=== VERIFYING FACULTY CONFLICTS ===")
        conflicts = verify_faculty_conflicts(phase5_sessions)
        
        if conflicts:
            print(f"[FAIL] Found {len(conflicts)} faculty conflicts:")
            for i, conflict in enumerate(conflicts, 1):
                print(f"  Conflict #{i}: {conflict['faculty']}")
                print(f"    Time: {conflict['time']}")
                print(f"    Sessions: {', '.join(conflict['sessions'])}")
        else:
            print("[OK] Faculty conflicts: PASS")
        print()
        
        # Verify lab faculty
        print("=== VERIFYING LAB FACULTY ASSIGNMENTS ===")
        lab_issues = verify_lab_faculty(phase5_sessions)
        
        if lab_issues:
            print(f"[FAIL] Found {len(lab_issues)} lab sessions with faculty:")
            for issue in lab_issues:
                print(f"  {issue}")
        else:
            print("[OK] Lab faculty assignments: PASS")
        print()
        
        # Summary
        print("=== VERIFICATION SUMMARY ===")
        print(f"Total Phase 5 sessions: {len(phase5_sessions)}")
        print(f"One-day-one-session violations: {len(violations)}")
        print(f"Faculty conflicts: {len(conflicts)}")
        print(f"Lab faculty issues: {len(lab_issues)}")
        
        if violations or conflicts or lab_issues:
            print("\n[FAIL] Issues found that need to be resolved!")
        else:
            print("\n[OK] All verification checks passed!")
            
    except Exception as e:
        print(f"Error during verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()


