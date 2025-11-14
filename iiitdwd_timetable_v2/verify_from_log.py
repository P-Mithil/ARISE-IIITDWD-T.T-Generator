#!/usr/bin/env python3
"""
Verify Timetable from CSV Log File
Analyzes the generated timetable log for issues
"""

import pandas as pd
import os
from datetime import time
from collections import defaultdict

def verify_from_log():
    """Verify timetable from CSV log file"""
    print("=" * 80)
    print("TIMETABLE VERIFICATION FROM LOG FILE")
    print("=" * 80)
    
    # Find latest log file
    log_dir = os.path.join(os.path.dirname(__file__), "DATA", "OUTPUT")
    if not os.path.exists(log_dir):
        print(f"ERROR: Output directory not found: {log_dir}")
        return False
    
    log_files = [f for f in os.listdir(log_dir) if f.startswith("time_slot_log_") and f.endswith(".csv")]
    if not log_files:
        print("ERROR: No log file found")
        return False
    
    log_files.sort(reverse=True)
    log_path = os.path.join(log_dir, log_files[0])
    
    print(f"\nAnalyzing log file: {log_files[0]}\n")
    
    # Load CSV
    df = pd.read_csv(log_path)
    print(f"Total sessions: {len(df)}")
    
    # Convert time strings to time objects
    df['Start'] = pd.to_datetime(df['Start Time'], format='%H:%M').dt.time
    df['End'] = pd.to_datetime(df['End Time'], format='%H:%M').dt.time
    
    # Statistics by phase
    print("\n" + "=" * 80)
    print("SESSION STATISTICS BY PHASE")
    print("=" * 80)
    phase_stats = df.groupby('Phase').agg({
        'Course Code': 'count',
        'Section': 'nunique',
        'Course Code': lambda x: x.nunique()
    }).rename(columns={'Course Code': 'Total Sessions'})
    print(df.groupby('Phase').size())
    
    # Session types
    print("\n" + "=" * 80)
    print("SESSION STATISTICS BY TYPE")
    print("=" * 80)
    print(df.groupby('Session Type').size())
    
    # Check 1: Time violations (outside 9:00-18:00)
    print("\n" + "=" * 80)
    print("CHECK 1: TIME RANGE VALIDATION (9:00-18:00)")
    print("=" * 80)
    time_start = time(9, 0)
    time_end = time(18, 0)
    
    violations = df[(df['Start'] < time_start) | (df['End'] > time_end)]
    if len(violations) > 0:
        print(f"[FAIL] Found {len(violations)} time violations:")
        for idx, row in violations.head(10).iterrows():
            print(f"  - {row['Course Code']}: {row['Start Time']}-{row['End Time']} on {row['Day']} ({row['Section']})")
        if len(violations) > 10:
            print(f"  ... and {len(violations) - 10} more violations")
        return False
    else:
        print("[PASS] All sessions are within 9:00-18:00")
    
    # Check 2: One session per day per course per section
    print("\n" + "=" * 80)
    print("CHECK 2: ONE SESSION PER DAY PER COURSE PER SECTION")
    print("=" * 80)
    df['Course_Base'] = df['Course Code'].str.replace('-TUT', '').str.replace('-LAB', '').str.replace('-ELECTIVE', '')
    same_day_sessions = df.groupby(['Section', 'Period', 'Day', 'Course_Base']).size()
    duplicates = same_day_sessions[same_day_sessions > 1]
    
    if len(duplicates) > 0:
        print(f"[WARNING] Found {len(duplicates)} courses with multiple sessions on same day:")
        for (section, period, day, course), count in duplicates.head(10).items():
            print(f"  - {course} in {section} {period} on {day}: {count} sessions")
        if len(duplicates) > 10:
            print(f"  ... and {len(duplicates) - 10} more")
    else:
        print("[PASS] One session per day per course per section rule followed")
    
    # Check 3: Room conflicts
    print("\n" + "=" * 80)
    print("CHECK 3: ROOM CONFLICTS")
    print("=" * 80)
    
    def check_overlap(start1, end1, start2, end2):
        """Check if two time ranges overlap"""
        return not (end1 <= start2 or end2 <= start1)
    
    room_conflicts = []
    for room in df['Room'].dropna().unique():
        room_sessions = df[df['Room'] == room].copy()
        for i, row1 in room_sessions.iterrows():
            for j, row2 in room_sessions.iterrows():
                if i >= j:
                    continue
                if row1['Day'] == row2['Day']:
                    if check_overlap(row1['Start'], row1['End'], row2['Start'], row2['End']):
                        room_conflicts.append({
                            'room': room,
                            'day': row1['Day'],
                            'session1': f"{row1['Course Code']} ({row1['Section']})",
                            'time1': f"{row1['Start Time']}-{row1['End Time']}",
                            'session2': f"{row2['Course Code']} ({row2['Section']})",
                            'time2': f"{row2['Start Time']}-{row2['End Time']}"
                        })
    
    if len(room_conflicts) > 0:
        print(f"[WARNING] Found {len(room_conflicts)} potential room conflicts:")
        for conflict in room_conflicts[:10]:
            print(f"  - {conflict['room']} on {conflict['day']}:")
            print(f"    {conflict['session1']} at {conflict['time1']}")
            print(f"    {conflict['session2']} at {conflict['time2']}")
        if len(room_conflicts) > 10:
            print(f"  ... and {len(room_conflicts) - 10} more")
    else:
        print("[PASS] No room conflicts found")
    
    # Check 4: Faculty conflicts (if faculty info available)
    print("\n" + "=" * 80)
    print("CHECK 4: FACULTY CONFLICTS")
    print("=" * 80)
    if 'Faculty' in df.columns and df['Faculty'].notna().any():
        faculty_conflicts = []
        for faculty in df['Faculty'].dropna().unique():
            if faculty and faculty != '' and faculty != 'TBD':
                faculty_sessions = df[df['Faculty'] == faculty].copy()
                for i, row1 in faculty_sessions.iterrows():
                    for j, row2 in faculty_sessions.iterrows():
                        if i >= j:
                            continue
                        if row1['Day'] == row2['Day']:
                            if check_overlap(row1['Start'], row1['End'], row2['Start'], row2['End']):
                                faculty_conflicts.append({
                                    'faculty': faculty,
                                    'day': row1['Day'],
                                    'session1': f"{row1['Course Code']} ({row1['Section']})",
                                    'time1': f"{row1['Start Time']}-{row1['End Time']}",
                                    'session2': f"{row2['Course Code']} ({row2['Section']})",
                                    'time2': f"{row2['Start Time']}-{row2['End Time']}"
                                })
        
        if len(faculty_conflicts) > 0:
            print(f"[FAIL] Found {len(faculty_conflicts)} faculty conflicts:")
            for conflict in faculty_conflicts[:10]:
                print(f"  - {conflict['faculty']} on {conflict['day']}:")
                print(f"    {conflict['session1']} at {conflict['time1']}")
                print(f"    {conflict['session2']} at {conflict['time2']}")
            if len(faculty_conflicts) > 10:
                print(f"  ... and {len(faculty_conflicts) - 10} more")
            return False
        else:
            print("[PASS] No faculty conflicts found")
    else:
        print("[SKIP] Faculty information not available in log")
    
    # Summary
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)
    print(f"Total sessions: {len(df)}")
    print(f"Time violations: {len(violations)}")
    print(f"Duplicate same-day sessions: {len(duplicates)}")
    print(f"Room conflicts: {len(room_conflicts)}")
    print(f"Faculty conflicts: {len(faculty_conflicts) if 'Faculty' in df.columns else 'N/A'}")
    
    if len(violations) == 0 and len(faculty_conflicts) == 0:
        print("\n[STATUS] PASS - No critical issues found!")
        return True
    else:
        print("\n[STATUS] FAIL - Critical issues found!")
        return False

if __name__ == "__main__":
    success = verify_from_log()
    exit(0 if success else 1)

