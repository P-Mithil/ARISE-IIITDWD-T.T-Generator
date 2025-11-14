#!/usr/bin/env python3
"""
Comprehensive verification script to check all scheduling rules:
1. One-day-one-session rule
2. Faculty conflict detection
3. Lab faculty assignments
4. Lunch break compliance
5. Room allocation
6. LTPSC requirements
"""

import sys
import os
from collections import defaultdict
from typing import List, Dict, Set
import pandas as pd

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def load_sessions_from_generation():
    """Load sessions by running the generation process"""
    try:
        from generate_24_sheets import generate_24_sheets
        from utils.data_loader import load_courses, load_sections, load_classrooms
        from modules_v2.phase3_elective_baskets_v2 import run_phase3
        from modules_v2.phase5_core_courses import run_phase5
        
        print("=== LOADING DATA FOR COMPREHENSIVE VERIFICATION ===")
        courses = load_courses()
        sections = load_sections()
        classrooms = load_classrooms()
        
        print("Running Phase 3...")
        elective_sessions = run_phase3(courses, sections)[1]
        
        print("Running Phase 5...")
        phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, [])
        
        return phase5_sessions, courses, sections, classrooms
        
    except Exception as e:
        print(f"Error loading sessions: {e}")
        return [], [], [], []

def verify_one_day_one_session_rule(sessions: List) -> Dict[str, List[str]]:
    """Verify one-day-one-session rule compliance"""
    print("\n=== VERIFYING ONE-DAY-ONE-SESSION RULE ===")
    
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
    
    return violations

def verify_faculty_conflicts(sessions: List) -> List[Dict]:
    """Verify faculty conflict detection"""
    print("\n=== VERIFYING FACULTY CONFLICTS ===")
    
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
    
    if conflicts:
        print(f"[FAIL] Found {len(conflicts)} faculty conflicts:")
        for i, conflict in enumerate(conflicts, 1):
            print(f"  Conflict #{i}: {conflict['faculty']}")
            print(f"    Time: {conflict['time']}")
            print(f"    Sessions: {', '.join(conflict['sessions'])}")
    else:
        print("[OK] Faculty conflicts: PASS")
    
    return conflicts

def verify_lab_faculty_assignments(sessions: List) -> List[str]:
    """Verify lab sessions don't have faculty"""
    print("\n=== VERIFYING LAB FACULTY ASSIGNMENTS ===")
    
    lab_issues = []
    
    for session in sessions:
        if hasattr(session, 'kind') and session.kind == 'P':
            if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various', '']:
                lab_issues.append(f"{session.course_code} ({session.section}) - Faculty: {session.faculty}")
    
    if lab_issues:
        print(f"[FAIL] Found {len(lab_issues)} lab sessions with faculty:")
        for issue in lab_issues:
            print(f"  {issue}")
    else:
        print("[OK] Lab faculty assignments: PASS")
    
    return lab_issues

def verify_lunch_break_compliance(sessions: List) -> List[str]:
    """Verify lunch break compliance"""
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
    
    for session in sessions:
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
    
    return lunch_violations

def verify_room_allocation(sessions: List) -> Dict[str, int]:
    """Verify room allocation and usage"""
    print("\n=== VERIFYING ROOM ALLOCATION ===")
    
    room_usage = defaultdict(int)
    room_conflicts = []
    
    # Track room usage by time
    room_schedule = defaultdict(lambda: defaultdict(list))
    
    for session in sessions:
        if hasattr(session, 'room') and hasattr(session, 'block'):
            room_usage[session.room] += 1
            time_key = f"{session.block.day}_{session.block.start}_{session.block.end}"
            room_schedule[session.room][time_key].append(session)
    
    # Check for room conflicts
    for room, time_slots in room_schedule.items():
        for time_key, sessions_at_time in time_slots.items():
            if len(sessions_at_time) > 1:
                room_conflicts.append(f"Room {room} at {time_key}: {len(sessions_at_time)} sessions")
    
    print(f"Room usage summary:")
    for room, count in sorted(room_usage.items()):
        print(f"  {room}: {count} sessions")
    
    if room_conflicts:
        print(f"[FAIL] Found {len(room_conflicts)} room conflicts:")
        for conflict in room_conflicts:
            print(f"  {conflict}")
    else:
        print("[OK] Room allocation: PASS")
    
    return room_usage

def verify_ltpsc_requirements(sessions: List, courses: List) -> Dict[str, List[str]]:
    """Verify LTPSC requirements are met"""
    print("\n=== VERIFYING LTPSC REQUIREMENTS ===")
    
    course_requirements = {}
    course_sessions = defaultdict(list)
    
    # Group sessions by course
    for session in sessions:
        if hasattr(session, 'course_code'):
            course_sessions[session.course_code].append(session)
    
    # Check LTPSC requirements
    ltpsc_violations = defaultdict(list)
    
    for course in courses:
        if hasattr(course, 'ltpsc') and course.ltpsc:
            try:
                # Parse LTPSC (e.g., "3-0-2-0-4")
                parts = course.ltpsc.split('-')
                if len(parts) >= 3:
                    L = int(parts[0])  # Lectures
                    T = int(parts[1])  # Tutorials  
                    P = int(parts[2])  # Practicals
                    
                    # Calculate required sessions
                    required_lectures = L // 1.5 if L > 0 else 0
                    required_tutorials = T // 1 if T > 0 else 0
                    required_practicals = P // 2 if P > 0 else 0
                    
                    # Count actual sessions
                    actual_lectures = len([s for s in course_sessions.get(course.code, []) if s.kind == 'L'])
                    actual_tutorials = len([s for s in course_sessions.get(course.code, []) if s.kind == 'T'])
                    actual_practicals = len([s for s in course_sessions.get(course.code, []) if s.kind == 'P'])
                    
                    # Check if requirements are met
                    if actual_lectures < required_lectures:
                        ltpsc_violations[course.code].append(f"Lectures: {actual_lectures}/{required_lectures}")
                    if actual_tutorials < required_tutorials:
                        ltpsc_violations[course.code].append(f"Tutorials: {actual_tutorials}/{required_tutorials}")
                    if actual_practicals < required_practicals:
                        ltpsc_violations[course.code].append(f"Practicals: {actual_practicals}/{required_practicals}")
                        
            except:
                continue
    
    if ltpsc_violations:
        print(f"[FAIL] Found {len(ltpsc_violations)} LTPSC violations:")
        for course_code, violations in ltpsc_violations.items():
            print(f"  {course_code}: {', '.join(violations)}")
    else:
        print("[OK] LTPSC requirements: PASS")
    
    return ltpsc_violations

def verify_time_range_compliance(sessions: List) -> List[str]:
    """Verify sessions are within college hours (9:00 AM - 6:00 PM)"""
    print("\n=== VERIFYING TIME RANGE COMPLIANCE ===")
    
    time_violations = []
    
    for session in sessions:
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
    
    return time_violations

def main():
    print("=== COMPREHENSIVE SCHEDULING RULES VERIFICATION ===\n")
    
    # Load sessions
    sessions, courses, sections, classrooms = load_sessions_from_generation()
    
    if not sessions:
        print("ERROR: Could not load sessions for verification!")
        return
    
    print(f"Loaded {len(sessions)} sessions for verification\n")
    
    # Run all verification checks
    one_day_violations = verify_one_day_one_session_rule(sessions)
    faculty_conflicts = verify_faculty_conflicts(sessions)
    lab_issues = verify_lab_faculty_assignments(sessions)
    lunch_violations = verify_lunch_break_compliance(sessions)
    room_usage = verify_room_allocation(sessions)
    ltpsc_violations = verify_ltpsc_requirements(sessions, courses)
    time_violations = verify_time_range_compliance(sessions)
    
    # Summary
    print("\n" + "="*60)
    print("=== COMPREHENSIVE VERIFICATION SUMMARY ===")
    print("="*60)
    
    total_issues = (len(one_day_violations) + len(faculty_conflicts) + len(lab_issues) + 
                   len(lunch_violations) + len(ltpsc_violations) + len(time_violations))
    
    print(f"Total sessions analyzed: {len(sessions)}")
    print(f"One-day-one-session violations: {len(one_day_violations)}")
    print(f"Faculty conflicts: {len(faculty_conflicts)}")
    print(f"Lab faculty issues: {len(lab_issues)}")
    print(f"Lunch break violations: {len(lunch_violations)}")
    print(f"LTPSC violations: {len(ltpsc_violations)}")
    print(f"Time range violations: {len(time_violations)}")
    print(f"Total issues found: {total_issues}")
    
    if total_issues == 0:
        print("\n🎉 [SUCCESS] All scheduling rules are being followed correctly!")
    else:
        print(f"\n⚠️  [ATTENTION] {total_issues} issues found that need to be addressed.")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    main()


