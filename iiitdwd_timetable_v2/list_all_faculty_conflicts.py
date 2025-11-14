#!/usr/bin/env python3
"""
List All Faculty Conflicts from Log File
"""

import pandas as pd
import os
from datetime import time
from collections import defaultdict

def list_all_faculty_conflicts():
    """List all faculty conflicts from CSV log file"""
    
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
    print("ALL FACULTY CONFLICTS")
    print("=" * 80)
    print(f"\nAnalyzing log file: {log_files[0]}\n")
    
    # Load CSV
    df = pd.read_csv(log_path)
    
    # Convert time strings to time objects
    df['Start'] = pd.to_datetime(df['Start Time'], format='%H:%M').dt.time
    df['End'] = pd.to_datetime(df['End Time'], format='%H:%M').dt.time
    
    # Filter sessions with faculty information
    df_with_faculty = df[df['Faculty'].notna() & (df['Faculty'] != '') & (df['Faculty'] != 'TBD')].copy()
    
    # Group by faculty and day
    faculty_conflicts = []
    
    def check_overlap(start1, end1, start2, end2):
        """Check if two time ranges overlap"""
        return not (end1 <= start2 or end2 <= start1)
    
    # Get unique faculty members
    faculty_list = df_with_faculty['Faculty'].unique()
    
    conflict_count = 0
    for faculty in sorted(faculty_list):
        faculty_sessions = df_with_faculty[df_with_faculty['Faculty'] == faculty].copy()
        
        # Group by day and period
        for day in faculty_sessions['Day'].unique():
            day_sessions = faculty_sessions[faculty_sessions['Day'] == day]
            
            # Check for overlaps within same day
            for i, row1 in day_sessions.iterrows():
                for j, row2 in day_sessions.iterrows():
                    if i >= j:
                        continue
                    
                    # Check if times overlap
                    if check_overlap(row1['Start'], row1['End'], row2['Start'], row2['End']):
                        conflict_count += 1
                        conflict_info = {
                            'faculty': faculty,
                            'day': day,
                            'session1': {
                                'course': row1['Course Code'],
                                'section': row1['Section'],
                                'period': row1['Period'],
                                'time': f"{row1['Start Time']}-{row1['End Time']}",
                                'room': row1['Room'],
                                'type': row1['Session Type']
                            },
                            'session2': {
                                'course': row2['Course Code'],
                                'section': row2['Section'],
                                'period': row2['Period'],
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
        key1 = (conflict['faculty'], conflict['day'], 
                conflict['session1']['course'], conflict['session1']['section'],
                conflict['session2']['course'], conflict['session2']['section'])
        key2 = (conflict['faculty'], conflict['day'],
                conflict['session2']['course'], conflict['session2']['section'],
                conflict['session1']['course'], conflict['session1']['section'])
        
        if key1 not in seen_conflicts and key2 not in seen_conflicts:
            seen_conflicts.add(key1)
            seen_conflicts.add(key2)
            unique_conflicts.append(conflict)
    
    # Sort by faculty, then day
    unique_conflicts.sort(key=lambda x: (x['faculty'], x['day']))
    
    print(f"Total unique faculty conflicts: {len(unique_conflicts)}\n")
    
    # Display all conflicts
    for idx, conflict in enumerate(unique_conflicts, 1):
        print(f"{idx}. {conflict['faculty']} - {conflict['day']}:")
        print(f"   Conflict 1: {conflict['session1']['course']} ({conflict['session1']['section']})")
        print(f"               Period: {conflict['session1']['period']}")
        print(f"               Time: {conflict['session1']['time']}")
        print(f"               Room: {conflict['session1']['room']}")
        print(f"               Type: {conflict['session1']['type']}")
        print(f"   Conflict 2: {conflict['session2']['course']} ({conflict['session2']['section']})")
        print(f"               Period: {conflict['session2']['period']}")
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
            conflict['session1']['section'] == conflict['session2']['section'] and
            conflict['session1']['period'] == conflict['session2']['period'] and
            conflict['session1']['time'] == conflict['session2']['time']):
            print(f"   NOTE: This appears to be a DUPLICATE SESSION!")
        
        print()
    
    print("=" * 80)
    print(f"SUMMARY: Found {len(unique_conflicts)} unique faculty conflicts")
    print("=" * 80)

if __name__ == "__main__":
    list_all_faculty_conflicts()

