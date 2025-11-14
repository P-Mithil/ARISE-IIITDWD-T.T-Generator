#!/usr/bin/env python3
"""
Debug script to check actual session scheduling and identify rule violations
"""

import sys
import os
from collections import defaultdict

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def debug_sessions():
    """Debug the actual session scheduling"""
    try:
        # Import the main generation function
        from generate_24_sheets import generate_24_sheets
        
        print("=== DEBUGGING SESSION SCHEDULING ===\n")
        
        # Run the generation process
        output_file = generate_24_sheets()
        print(f"\nGenerated: {output_file}")
        
        # Now let's manually check the sessions by running Phase 5 directly
        from utils.data_loader import load_courses, load_sections, load_classrooms
        from modules_v2.phase3_elective_baskets_v2 import run_phase3
        from modules_v2.phase5_core_courses import run_phase5
        
        print("\n=== LOADING DATA FOR DEBUGGING ===")
        courses = load_courses()
        sections = load_sections()
        classrooms = load_classrooms()
        
        print("Running Phase 3...")
        elective_sessions = run_phase3(courses, sections)[1]
        
        print("Running Phase 5...")
        phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, [])
        
        print(f"\n=== PHASE 5 SESSIONS ANALYSIS ===")
        print(f"Total Phase 5 sessions: {len(phase5_sessions)}")
        
        # Group by section and day
        section_day_sessions = defaultdict(list)
        faculty_time_sessions = defaultdict(list)
        
        for session in phase5_sessions:
            if hasattr(session, 'section') and hasattr(session, 'block'):
                # Check one-day-one-session rule
                key = f"{session.section}_{session.block.day}"
                section_day_sessions[key].append(session)
                
                # Check faculty conflicts
                if hasattr(session, 'faculty') and session.faculty:
                    time_key = f"{session.block.day}_{session.block.start}_{session.block.end}"
                    faculty_time_sessions[f"{session.faculty}_{time_key}"].append(session)
        
        # Check one-day-one-session violations
        print("\n=== ONE-DAY-ONE-SESSION RULE CHECK ===")
        violations = []
        for key, sessions in section_day_sessions.items():
            if len(sessions) > 1:
                violations.append((key, sessions))
                print(f"[VIOLATION] {key}: {len(sessions)} sessions")
                for s in sessions:
                    print(f"  - {s.course_code} ({s.period}) - {s.faculty} - {s.block.start}-{s.block.end}")
        
        if not violations:
            print("[OK] One-day-one-session rule: PASS")
        else:
            print(f"[FAIL] Found {len(violations)} violations")
        
        # Check faculty conflicts
        print("\n=== FACULTY CONFLICT CHECK ===")
        conflicts = []
        for key, sessions in faculty_time_sessions.items():
            if len(sessions) > 1:
                conflicts.append((key, sessions))
                faculty, time = key.split('_', 1)
                print(f"[CONFLICT] {faculty} at {time}: {len(sessions)} sessions")
                for s in sessions:
                    print(f"  - {s.course_code} ({s.section}-{s.period})")
        
        if not conflicts:
            print("[OK] Faculty conflicts: PASS")
        else:
            print(f"[FAIL] Found {len(conflicts)} faculty conflicts")
        
        # Check lab faculty
        print("\n=== LAB FACULTY CHECK ===")
        lab_issues = []
        for session in phase5_sessions:
            if hasattr(session, 'kind') and session.kind == 'P':
                if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various', '']:
                    lab_issues.append(session)
                    print(f"[ISSUE] Lab session with faculty: {session.course_code} ({session.section}) - {session.faculty}")
        
        if not lab_issues:
            print("[OK] Lab faculty assignments: PASS")
        else:
            print(f"[FAIL] Found {len(lab_issues)} lab sessions with faculty")
        
        print(f"\n=== SUMMARY ===")
        print(f"One-day-one-session violations: {len(violations)}")
        print(f"Faculty conflicts: {len(conflicts)}")
        print(f"Lab faculty issues: {len(lab_issues)}")
        
    except Exception as e:
        print(f"Error during debugging: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_sessions()


