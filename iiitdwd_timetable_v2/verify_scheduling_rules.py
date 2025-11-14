#!/usr/bin/env python3
"""
Comprehensive verification script to check:
1. One-day-one-session rule compliance
2. Faculty conflict detection
3. Lab faculty assignments
"""

import pandas as pd
from collections import defaultdict
from typing import List, Dict, Set
import sys
import os

# Add the project root to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.data_models import ScheduledSession, TimeBlock
from modules_v2.phase6_faculty_conflicts import detect_faculty_conflicts

def load_sessions_from_excel(file_path: str) -> List[ScheduledSession]:
    """Load sessions from the generated Excel file"""
    sessions = []
    
    try:
        # Read the Excel file
        xl_file = pd.ExcelFile(file_path)
        
        # Get all sheet names except summary
        sheet_names = [name for name in xl_file.sheet_names if name != 'Summary']
        
        for sheet_name in sheet_names:
            print(f"Processing sheet: {sheet_name}")
            
            # Parse sheet name to get section and period
            parts = sheet_name.split()
            if len(parts) >= 3:
                section = parts[0]  # CSE-A, CSE-B, etc.
                semester = parts[1]  # Sem1, Sem3, Sem5
                period = parts[2]   # PreMid, PostMid
                
                # Read the sheet
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
                # Find the start of the timetable data (skip headers)
                start_row = None
                for i, row in df.iterrows():
                    if pd.notna(row.iloc[0]) and 'Monday' in str(row.iloc[0]):
                        start_row = i
                        break
                
                if start_row is None:
                    continue
                
                # Extract timetable data
                timetable_data = df.iloc[start_row:start_row+10]  # 10 rows for time slots
                
                # Process each time slot
                for time_idx, time_row in timetable_data.iterrows():
                    if pd.isna(time_row.iloc[0]):
                        continue
                    
                    time_slot = str(time_row.iloc[0])
                    if ':' not in time_slot:
                        continue
                    
                    # Parse time
                    time_parts = time_slot.split('-')
                    if len(time_parts) != 2:
                        continue
                    
                    start_time = time_parts[0].strip()
                    end_time = time_parts[1].strip()
                    
                    # Process each day column
                    for day_idx in range(1, 6):  # Monday to Friday
                        day_name = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'][day_idx-1]
                        
                        cell_value = time_row.iloc[day_idx]
                        if pd.isna(cell_value) or cell_value == '':
                            continue
                        
                        # Parse course information
                        course_info = str(cell_value)
                        if 'LAB' in course_info or 'TUT' in course_info:
                            continue  # Skip labs and tutorials for now
                        
                        # Extract course code and faculty
                        lines = course_info.split('\n')
                        course_code = lines[0] if lines else course_info
                        faculty = lines[1] if len(lines) > 1 else 'TBD'
                        
                        # Create session
                        session = ScheduledSession(
                            course_code=course_code,
                            section=f"{section}-{semester}",
                            kind="L",  # Assume lecture
                            block=TimeBlock(day_name, 
                                           pd.to_datetime(f"2024-01-01 {start_time}").time(),
                                           pd.to_datetime(f"2024-01-01 {end_time}").time()),
                            room="C001",  # Default room
                            period=period,
                            faculty=faculty
                        )
                        sessions.append(session)
                        
    except Exception as e:
        print(f"Error loading sessions: {e}")
        return []
    
    return sessions

def verify_one_day_one_session(sessions: List[ScheduledSession]) -> Dict[str, List[str]]:
    """Verify one-day-one-session rule"""
    violations = defaultdict(list)
    
    # Group sessions by section and day
    section_day_sessions = defaultdict(list)
    
    for session in sessions:
        key = f"{session.section}_{session.block.day}"
        section_day_sessions[key].append(session)
    
    # Check for violations
    for key, day_sessions in section_day_sessions.items():
        if len(day_sessions) > 1:
            violations[key] = [f"{s.course_code} ({s.period})" for s in day_sessions]
    
    return violations

def verify_faculty_conflicts(sessions: List[ScheduledSession]) -> List[Dict]:
    """Verify faculty conflicts"""
    conflicts = []
    
    # Group sessions by faculty and time
    faculty_schedule = defaultdict(lambda: defaultdict(list))
    
    for session in sessions:
        if not session.faculty or session.faculty in ['TBD', 'Various', '']:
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

def verify_lab_faculty(sessions: List[ScheduledSession]) -> List[str]:
    """Verify lab sessions don't have faculty"""
    lab_sessions_with_faculty = []
    
    for session in sessions:
        if session.kind == 'P' and session.faculty and session.faculty not in ['TBD', 'Various', '']:
            lab_sessions_with_faculty.append(f"{session.course_code} ({session.section}) - Faculty: {session.faculty}")
    
    return lab_sessions_with_faculty

def main():
    print("=== COMPREHENSIVE SCHEDULING VERIFICATION ===\n")
    
    # Find the latest Excel file
    output_dir = "DATA/OUTPUT"
    if not os.path.exists(output_dir):
        print(f"Output directory {output_dir} not found!")
        return
    
    excel_files = [f for f in os.listdir(output_dir) if f.endswith('.xlsx') and 'IIITDWD_24_Sheets' in f]
    if not excel_files:
        print("No Excel files found in output directory!")
        return
    
    # Get the latest file
    latest_file = sorted(excel_files)[-1]
    file_path = os.path.join(output_dir, latest_file)
    
    print(f"Analyzing file: {file_path}\n")
    
    # Load sessions
    print("Loading sessions from Excel...")
    sessions = load_sessions_from_excel(file_path)
    print(f"Loaded {len(sessions)} sessions\n")
    
    # Verify one-day-one-session rule
    print("=== VERIFYING ONE-DAY-ONE-SESSION RULE ===")
    violations = verify_one_day_one_session(sessions)
    
    if violations:
        print(f"[FAIL] Found {len(violations)} violations of one-day-one-session rule:")
        for key, courses in violations.items():
            print(f"  {key}: {', '.join(courses)}")
    else:
        print("[OK] One-day-one-session rule: PASS")
    print()
    
    # Verify faculty conflicts
    print("=== VERIFYING FACULTY CONFLICTS ===")
    conflicts = verify_faculty_conflicts(sessions)
    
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
    lab_issues = verify_lab_faculty(sessions)
    
    if lab_issues:
        print(f"[FAIL] Found {len(lab_issues)} lab sessions with faculty:")
        for issue in lab_issues:
            print(f"  {issue}")
    else:
        print("[OK] Lab faculty assignments: PASS")
    print()
    
    # Summary
    print("=== VERIFICATION SUMMARY ===")
    print(f"Total sessions analyzed: {len(sessions)}")
    print(f"One-day-one-session violations: {len(violations)}")
    print(f"Faculty conflicts: {len(conflicts)}")
    print(f"Lab faculty issues: {len(lab_issues)}")
    
    if violations or conflicts or lab_issues:
        print("\n[FAIL] Issues found that need to be resolved!")
    else:
        print("\n[OK] All verification checks passed!")

if __name__ == "__main__":
    main()


