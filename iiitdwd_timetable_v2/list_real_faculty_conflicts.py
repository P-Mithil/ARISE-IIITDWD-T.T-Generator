#!/usr/bin/env python3
"""
List REAL Faculty Conflicts (Only within same period)
PRE vs POST conflicts are NOT conflicts - they are different periods
"""

import pandas as pd
import os
from datetime import time
from collections import defaultdict

def list_real_faculty_conflicts():
    """List only REAL faculty conflicts (same period, overlapping times)"""
    
    # Find latest log file
    log_dir = os.path.join(os.path.dirname(__file__), "DATA", "OUTPUT")
    if not os.path.exists(log_dir):
        print(f"ERROR: Output directory not found: {log_dir}")
        return
    
    log_files = [f for f in os.listdir(log_dir) if f.startswith("time_slot_log_") and f.endswith(".csv")]
    if not log_files:
        print("ERROR: No log file found")
        return
    
    log_files.sort(reverse=True)
    log_path = os.path.join(log_dir, log_files[0])
    
    print("=" * 80)
    print("REAL FACULTY CONFLICTS (Same Period Only)")
    print("=" * 80)
    print("\nNOTE: PRE vs POST conflicts are NOT real conflicts (different periods)")
    print("Only conflicts within the SAME period (PRE vs PRE or POST vs POST) are real conflicts\n")
    print(f"Analyzing log file: {log_files[0]}\n")
    
    # Load CSV
    df = pd.read_csv(log_path)
    
    # Convert time strings to time objects
    df['Start'] = pd.to_datetime(df['Start Time'], format='%H:%M').dt.time
    df['End'] = pd.to_datetime(df['End Time'], format='%H:%M').dt.time
    
    # Filter sessions with faculty information (exclude labs for faculty conflict check)
    df_with_faculty = df[
        (df['Faculty'].notna()) & 
        (df['Faculty'] != '') & 
        (df['Faculty'] != 'TBD') &
        (df['Session Type'] != 'P')  # Exclude practicals
    ].copy()
    
    # Group by faculty, day, and PERIOD (same period only)
    faculty_conflicts = []
    
    def check_overlap(start1, end1, start2, end2):
        """Check if two time ranges overlap"""
        return not (end1 <= start2 or end2 <= start1)
    
    # Get unique faculty members
    faculty_list = df_with_faculty['Faculty'].unique()
    
    conflict_count = 0
    for faculty in sorted(faculty_list):
        faculty_sessions = df_with_faculty[df_with_faculty['Faculty'] == faculty].copy()
        
        # Group by day AND period (only check conflicts within same period)
        for day in faculty_sessions['Day'].unique():
            day_sessions = faculty_sessions[faculty_sessions['Day'] == day]
            
            # Group by period
            for period in day_sessions['Period'].unique():
                period_sessions = day_sessions[day_sessions['Period'] == period]
                
                # Check for overlaps within same day AND same period
                for i, row1 in period_sessions.iterrows():
                    for j, row2 in period_sessions.iterrows():
                        if i >= j:
                            continue
                        
                        # Check if times overlap
                        if check_overlap(row1['Start'], row1['End'], row2['Start'], row2['End']):
                            conflict_count += 1
                            conflict_info = {
                                'faculty': faculty,
                                'day': day,
                                'period': period,
                                'session1': {
                                    'course': row1['Course Code'],
                                    'section': row1['Section'],
                                    'time': f"{row1['Start Time']}-{row1['End Time']}",
                                    'room': row1['Room'],
                                    'type': row1['Session Type']
                                },
                                'session2': {
                                    'course': row2['Course Code'],
                                    'section': row2['Section'],
                                    'time': f"{row2['Start Time']}-{row2['End Time']}",
                                    'room': row2['Room'],
                                    'type': row2['Session Type']
                                },
                                'overlap_start': max(row1['Start'], row2['Start']),
                                'overlap_end': min(row1['End'], row2['End'])
                            }
                            faculty_conflicts.append(conflict_info)
    
    # Remove duplicates (same conflict from different direction)
    unique_conflicts = []
    seen_conflicts = set()
    
    for conflict in faculty_conflicts:
        # Create unique key for conflict
        key1 = (conflict['faculty'], conflict['day'], conflict['period'],
                conflict['session1']['course'], conflict['session1']['section'],
                conflict['session2']['course'], conflict['session2']['section'])
        key2 = (conflict['faculty'], conflict['day'], conflict['period'],
                conflict['session2']['course'], conflict['session2']['section'],
                conflict['session1']['course'], conflict['session1']['section'])
        
        if key1 not in seen_conflicts and key2 not in seen_conflicts:
            seen_conflicts.add(key1)
            seen_conflicts.add(key2)
            unique_conflicts.append(conflict)
    
    # Sort by faculty, then day, then period
    unique_conflicts.sort(key=lambda x: (x['faculty'], x['day'], x['period']))
    
    print(f"Total REAL faculty conflicts (same period): {len(unique_conflicts)}\n")
    
    # Display all conflicts
    for idx, conflict in enumerate(unique_conflicts, 1):
        print(f"{idx}. {conflict['faculty']} - {conflict['day']} ({conflict['period']} period):")
        print(f"   Conflict 1: {conflict['session1']['course']} ({conflict['session1']['section']})")
        print(f"               Time: {conflict['session1']['time']}")
        print(f"               Room: {conflict['session1']['room']}")
        print(f"               Type: {conflict['session1']['type']}")
        print(f"   Conflict 2: {conflict['session2']['course']} ({conflict['session2']['section']})")
        print(f"               Time: {conflict['session2']['time']}")
        print(f"               Room: {conflict['session2']['room']}")
        print(f"               Type: {conflict['session2']['type']}")
        
        # Calculate overlap duration
        overlap_duration = (pd.Timestamp.combine(pd.Timestamp.min, conflict['overlap_end']) - 
                           pd.Timestamp.combine(pd.Timestamp.min, conflict['overlap_start']))
        overlap_minutes = overlap_duration.total_seconds() / 60
        
        print(f"   Overlap: {conflict['overlap_start'].strftime('%H:%M')}-{conflict['overlap_end'].strftime('%H:%M')} ({overlap_minutes:.0f} minutes)")
        
        # Check if it's a duplicate session
        if (conflict['session1']['course'] == conflict['session2']['course'] and
            conflict['session1']['section'] == conflict['session2']['section']):
            print(f"   NOTE: Same course, same section - likely DUPLICATE SESSION!")
        elif (conflict['session1']['course'] == conflict['session2']['course'] and
              conflict['session1']['section'] != conflict['session2']['section']):
            print(f"   NOTE: Same course, different sections - might be intentional for combined class")
        
        print()
    
    print("=" * 80)
    print(f"SUMMARY: Found {len(unique_conflicts)} REAL faculty conflicts (same period only)")
    print("=" * 80)
    
    # Count by faculty
    faculty_conflict_count = defaultdict(int)
    for conflict in unique_conflicts:
        faculty_conflict_count[conflict['faculty']] += 1
    
    print("\nConflicts by faculty:")
    for faculty, count in sorted(faculty_conflict_count.items()):
        print(f"  - {faculty}: {count} conflict(s)")

if __name__ == "__main__":
    list_real_faculty_conflicts()

