#!/usr/bin/env python3
"""
Simple verification script to check scheduling rules by running the generation process
"""

import sys
import os
from collections import defaultdict

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def main():
    print("=== COMPREHENSIVE SCHEDULING RULES VERIFICATION ===\n")
    
    try:
        # Import and run the generation process
        from generate_24_sheets import generate_24_sheets
        
        print("Running timetable generation to get sessions...")
        output_file = generate_24_sheets()
        print(f"Generated: {output_file}\n")
        
        # Now let's manually check the sessions by running Phase 5 directly
        print("=== LOADING DATA FOR VERIFICATION ===")
        
        # Import required modules
        from utils.data_loader import load_courses, load_sections, load_classrooms
        from modules_v2.phase3_elective_baskets_v2 import run_phase3
        from modules_v2.phase5_core_courses import run_phase5
        
        courses = load_courses()
        sections = load_sections()
        classrooms = load_classrooms()
        
        print("Running Phase 3...")
        elective_sessions = run_phase3(courses, sections)[1]
        
        print("Running Phase 5...")
        phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, [])
        
        print(f"\nLoaded {len(phase5_sessions)} Phase 5 sessions for verification\n")
        
        # Verify one-day-one-session rule
        print("=== VERIFYING ONE-DAY-ONE-SESSION RULE ===")
        violations = defaultdict(list)
        
        # Group sessions by section and day
        section_day_sessions = defaultdict(list)
        
        for session in phase5_sessions:
            if hasattr(session, 'section') and hasattr(session, 'block'):
                key = f"{session.section}_{session.block.day}"
                section_day_sessions[key].append(session)
        
        # Check for violations
        for key, day_sessions in section_day_sessions.items():
            if len(day_sessions) > 1:
                # Group by course code to check if same course has multiple sessions
                course_groups = defaultdict(list)
                for s in day_sessions:
                    course_groups[s.course_code].append(s)
                
                # Check if any course has multiple sessions on same day
                for course_code, course_sessions in course_groups.items():
                    if len(course_sessions) > 1:
                        violations[key].extend([f"{s.course_code} ({s.period})" for s in course_sessions])
        
        if violations:
            print(f"[FAIL] Found {len(violations)} violations of one-day-one-session rule:")
            for key, courses in violations.items():
                print(f"  {key}: {', '.join(courses)}")
        else:
            print("[OK] One-day-one-session rule: PASS")
        
        # Verify faculty conflicts
        print("\n=== VERIFYING FACULTY CONFLICTS ===")
        conflicts = []
        
        # Group sessions by faculty and time
        faculty_schedule = defaultdict(lambda: defaultdict(list))
        
        for session in phase5_sessions:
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
        
        if conflicts:
            print(f"[FAIL] Found {len(conflicts)} faculty conflicts:")
            for i, conflict in enumerate(conflicts, 1):
                print(f"  Conflict #{i}: {conflict['faculty']}")
                print(f"    Time: {conflict['time']}")
                print(f"    Sessions: {', '.join(conflict['sessions'])}")
        else:
            print("[OK] Faculty conflicts: PASS")
        
        # Verify lab faculty assignments
        print("\n=== VERIFYING LAB FACULTY ASSIGNMENTS ===")
        lab_issues = []
        
        for session in phase5_sessions:
            if hasattr(session, 'kind') and session.kind == 'P':
                if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various', '']:
                    lab_issues.append(f"{session.course_code} ({session.section}) - Faculty: {session.faculty}")
        
        if lab_issues:
            print(f"[FAIL] Found {len(lab_issues)} lab sessions with faculty:")
            for issue in lab_issues:
                print(f"  {issue}")
        else:
            print("[OK] Lab faculty assignments: PASS")
        
        # Verify time range compliance (9:00 AM - 6:00 PM)
        print("\n=== VERIFYING TIME RANGE COMPLIANCE ===")
        time_violations = []
        
        for session in phase5_sessions:
            if hasattr(session, 'block'):
                start_time = session.block.start
                end_time = session.block.end
                
                # Check if session starts before 9:00 AM or ends after 6:00 PM
                if start_time.hour < 9 or end_time.hour > 18 or (end_time.hour == 18 and end_time.minute > 0):
                    time_violations.append(f"{session.course_code} ({session.section}) - {session.block.day} {start_time}-{end_time}")
        
        if time_violations:
            print(f"[FAIL] Found {len(time_violations)} time range violations:")
            for violation in time_violations:
                print(f"  {violation}")
        else:
            print("[OK] Time range compliance: PASS")
        
        # Verify lunch break compliance
        print("\n=== VERIFYING LUNCH BREAK COMPLIANCE ===")
        lunch_violations = []
        
        # Define lunch blocks by semester
        lunch_blocks = {
            1: [("Monday", "12:30", "13:30"), ("Tuesday", "12:30", "13:30"), ("Wednesday", "12:30", "13:30"), 
                ("Thursday", "12:30", "13:30"), ("Friday", "12:30", "13:30")],
            3: [("Monday", "12:45", "13:45"), ("Tuesday", "12:45", "13:45"), ("Wednesday", "12:45", "13:45"), 
                ("Thursday", "12:45", "13:45"), ("Friday", "12:45", "13:45")],
            5: [("Monday", "13:00", "14:00"), ("Tuesday", "13:00", "14:00"), ("Wednesday", "13:00", "14:00"), 
                ("Thursday", "13:00", "14:00"), ("Friday", "13:00", "14:00")]
        }
        
        for session in phase5_sessions:
            if hasattr(session, 'section') and hasattr(session, 'block'):
                # Extract semester from section
                try:
                    semester = int(session.section.split('-')[2].replace('Sem', ''))
                    if semester in lunch_blocks:
                        for day, start_time, end_time in lunch_blocks[semester]:
                            if session.block.day == day:
                                # Check if session overlaps with lunch
                                session_start = f"{session.block.start.hour:02d}:{session.block.start.minute:02d}"
                                session_end = f"{session.block.end.hour:02d}:{session.block.end.minute:02d}"
                                
                                if (session_start < end_time and session_end > start_time):
                                    lunch_violations.append(f"{session.course_code} ({session.section}) - {day} {session_start}-{session_end} overlaps lunch {start_time}-{end_time}")
                except:
                    continue
        
        if lunch_violations:
            print(f"[FAIL] Found {len(lunch_violations)} lunch break violations:")
            for violation in lunch_violations:
                print(f"  {violation}")
        else:
            print("[OK] Lunch break compliance: PASS")
        
        # Summary
        print("\n" + "="*60)
        print("=== COMPREHENSIVE VERIFICATION SUMMARY ===")
        print("="*60)
        
        total_issues = (len(violations) + len(conflicts) + len(lab_issues) + 
                       len(lunch_violations) + len(time_violations))
        
        print(f"Total sessions analyzed: {len(phase5_sessions)}")
        print(f"One-day-one-session violations: {len(violations)}")
        print(f"Faculty conflicts: {len(conflicts)}")
        print(f"Lab faculty issues: {len(lab_issues)}")
        print(f"Lunch break violations: {len(lunch_violations)}")
        print(f"Time range violations: {len(time_violations)}")
        print(f"Total issues found: {total_issues}")
        
        if total_issues == 0:
            print("\n🎉 [SUCCESS] All scheduling rules are being followed correctly!")
        else:
            print(f"\n⚠️  [ATTENTION] {total_issues} issues found that need to be addressed.")
        
        print("\n" + "="*60)
        
    except Exception as e:
        print(f"Error during verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()


