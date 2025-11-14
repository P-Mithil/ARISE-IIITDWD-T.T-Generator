#!/usr/bin/env python3
"""
Verify REAL Conflicts Only
- Faculty: Same faculty, SAME PERIOD, overlapping times = CONFLICT
- Room: Same room, SAME PERIOD, overlapping times = CONFLICT
- PRE vs POST conflicts = OK (different periods)
"""

import sys
import os
from collections import defaultdict
from datetime import time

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

def check_time_overlap(start1, end1, start2, end2):
    """Check if two time ranges overlap"""
    return not (end1 <= start2 or end2 <= start1)

def verify_real_faculty_conflicts():
    """Verify REAL faculty conflicts: Same faculty, SAME PERIOD, overlapping times"""
    print("\n" + "="*80)
    print("REAL FACULTY CONFLICTS (Same Period, Overlapping Times Only)")
    print("="*80)
    print("\nNOTE: PRE vs POST conflicts are OK (different periods)")
    print("Only conflicts within SAME period with overlapping times are real conflicts\n")
    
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
    print("Running phases to collect all sessions...")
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
    
    # Collect all sessions with faculty info
    faculty_sessions = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    # Structure: faculty -> period -> day -> [sessions]
    
    for session in elective_sessions:
        if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various']:
            if session.kind != 'P':  # Skip labs for faculty conflict check
                period = getattr(session, 'period', 'PRE')
                faculty_sessions[session.faculty][period][session.block.day].append({
                    'course': session.course_code,
                    'section': session.section,
                    'start': session.block.start,
                    'end': session.block.end,
                    'type': 'elective'
                })
    
    for session in phase5_sessions:
        if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various']:
            if session.kind != 'P':  # Skip labs
                period = getattr(session, 'period', 'PRE')
                faculty_sessions[session.faculty][period][session.block.day].append({
                    'course': session.course_code,
                    'section': session.section,
                    'start': session.block.start,
                    'end': session.block.end,
                    'type': 'phase5'
                })
    
    for session in phase7_sessions:
        if hasattr(session, 'faculty') and session.faculty and session.faculty not in ['TBD', 'Various']:
            if session.kind != 'P':  # Skip labs
                period = getattr(session, 'period', 'PRE')
                faculty_sessions[session.faculty][period][session.block.day].append({
                    'course': session.course_code,
                    'section': session.section,
                    'start': session.block.start,
                    'end': session.block.end,
                    'type': 'phase7'
                })
    
    # Find REAL conflicts: Same faculty, SAME period, SAME day, overlapping times
    real_conflicts = []
    for faculty, periods_dict in faculty_sessions.items():
        for period, days_dict in periods_dict.items():
            for day, sessions_list in days_dict.items():
                # Check each pair for overlap
                for i, s1 in enumerate(sessions_list):
                    for j, s2 in enumerate(sessions_list[i+1:], i+1):
                        if check_time_overlap(s1['start'], s1['end'], s2['start'], s2['end']):
                            # Check if different courses/sections (not duplicate)
                            key1 = f"{s1['course']}_{s1['section']}"
                            key2 = f"{s2['course']}_{s2['section']}"
                            if key1 != key2:
                                real_conflicts.append({
                                    'faculty': faculty,
                                    'period': period,
                                    'day': day,
                                    'session1': s1,
                                    'session2': s2
                                })
    
    # Remove duplicates
    unique_conflicts = []
    seen = set()
    for conflict in real_conflicts:
        key = tuple(sorted([
            (conflict['session1']['course'], conflict['session1']['section']),
            (conflict['session2']['course'], conflict['session2']['section'])
        ]))
        if key not in seen:
            seen.add(key)
            unique_conflicts.append(conflict)
    
    print(f"\n[RESULT] Found {len(unique_conflicts)} REAL faculty conflicts")
    print("(Same period, overlapping times, different courses/sections)\n")
    
    if len(unique_conflicts) > 0:
        print("[FAIL] Real faculty conflicts:")
        for idx, conflict in enumerate(unique_conflicts, 1):
            print(f"\n  {idx}. {conflict['faculty']} - {conflict['day']} ({conflict['period']} period):")
            print(f"     Session 1: {conflict['session1']['course']} ({conflict['session1']['section']})")
            print(f"                {conflict['session1']['start'].strftime('%H:%M')}-{conflict['session1']['end'].strftime('%H:%M')}")
            print(f"     Session 2: {conflict['session2']['course']} ({conflict['session2']['section']})")
            print(f"                {conflict['session2']['start'].strftime('%H:%M')}-{conflict['session2']['end'].strftime('%H:%M')}")
        
        # Count by faculty
        faculty_counts = defaultdict(int)
        for conflict in unique_conflicts:
            faculty_counts[conflict['faculty']] += 1
        print("\n  Conflicts by faculty:")
        for faculty, count in sorted(faculty_counts.items()):
            print(f"    - {faculty}: {count} conflict(s)")
    else:
        print("[PASS] No real faculty conflicts found!")
    
    return len(unique_conflicts), unique_conflicts


def verify_real_room_conflicts():
    """Verify REAL room conflicts: Same room, SAME PERIOD, overlapping times"""
    print("\n" + "="*80)
    print("REAL ROOM CONFLICTS (Same Period, Overlapping Times Only)")
    print("="*80)
    print("\nNOTE: PRE vs POST conflicts are OK (different periods)")
    print("Same room at different times is OK")
    print("Only conflicts: Same room, SAME period, SAME time slot = CONFLICT\n")
    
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
    print("Running phases to collect all sessions...")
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
    room_sessions = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    # Structure: room -> period -> day -> [sessions]
    
    for session in elective_sessions:
        if hasattr(session, 'room') and session.room:
            period = getattr(session, 'period', 'PRE')
            room_sessions[session.room][period][session.block.day].append({
                'course': session.course_code,
                'section': session.section,
                'start': session.block.start,
                'end': session.block.end
            })
    
    for session in combined_sessions:
        if isinstance(session, dict):
            room = session.get('room', '')
            if room:
                period = session.get('period', 'PRE')
                time_block = session.get('time_block')
                if time_block:
                    sections_list = session.get('sections', [])
                    for section in sections_list:
                        room_sessions[room][period][time_block.day].append({
                            'course': session.get('course_code', ''),
                            'section': section,
                            'start': time_block.start,
                            'end': time_block.end
                        })
    
    for session in phase5_sessions:
        if hasattr(session, 'room') and session.room:
            period = getattr(session, 'period', 'PRE')
            room_sessions[session.room][period][session.block.day].append({
                'course': session.course_code,
                'section': session.section,
                'start': session.block.start,
                'end': session.block.end
            })
    
    for session in phase7_sessions:
        if hasattr(session, 'room') and session.room:
            period = getattr(session, 'period', 'PRE')
            room_sessions[session.room][period][session.block.day].append({
                'course': session.course_code,
                'section': session.section,
                'start': session.block.start,
                'end': session.block.end
            })
    
    # Find REAL conflicts: Same room, SAME period, SAME day, overlapping times
    real_conflicts = []
    for room, periods_dict in room_sessions.items():
        for period, days_dict in periods_dict.items():
            for day, sessions_list in days_dict.items():
                # Check each pair for overlap
                for i, s1 in enumerate(sessions_list):
                    for j, s2 in enumerate(sessions_list[i+1:], i+1):
                        if check_time_overlap(s1['start'], s1['end'], s2['start'], s2['end']):
                            real_conflicts.append({
                                'room': room,
                                'period': period,
                                'day': day,
                                'session1': s1,
                                'session2': s2
                            })
    
    print(f"\n[RESULT] Found {len(real_conflicts)} REAL room conflicts")
    print("(Same room, same period, overlapping times)\n")
    
    if len(real_conflicts) > 0:
        print("[FAIL] Real room conflicts:")
        for idx, conflict in enumerate(real_conflicts[:20], 1):  # Show first 20
            print(f"\n  {idx}. {conflict['room']} - {conflict['day']} ({conflict['period']} period):")
            print(f"     Session 1: {conflict['session1']['course']} ({conflict['session1']['section']})")
            print(f"                {conflict['session1']['start'].strftime('%H:%M')}-{conflict['session1']['end'].strftime('%H:%M')}")
            print(f"     Session 2: {conflict['session2']['course']} ({conflict['session2']['section']})")
            print(f"                {conflict['session2']['start'].strftime('%H:%M')}-{conflict['session2']['end'].strftime('%H:%M')}")
        if len(real_conflicts) > 20:
            print(f"\n     ... and {len(real_conflicts) - 20} more conflicts")
        
        # Count by room
        room_counts = defaultdict(int)
        for conflict in real_conflicts:
            room_counts[conflict['room']] += 1
        print("\n  Conflicts by room:")
        for room, count in sorted(room_counts.items()):
            print(f"    - {room}: {count} conflict(s)")
    else:
        print("[PASS] No real room conflicts found!")
    
    return len(real_conflicts), real_conflicts


def main():
    """Run verification for real conflicts only"""
    print("="*80)
    print("VERIFYING REAL CONFLICTS ONLY")
    print("="*80)
    print("\nRules:")
    print("  - Faculty conflicts: Same faculty, SAME PERIOD, overlapping times")
    print("  - Room conflicts: Same room, SAME PERIOD, overlapping times")
    print("  - PRE vs POST conflicts = OK (different periods)")
    print("  - Same room/faculty at different times = OK")
    print("="*80)
    
    # Verify faculty conflicts
    faculty_count, faculty_conflicts = verify_real_faculty_conflicts()
    
    # Verify room conflicts
    room_count, room_conflicts = verify_real_room_conflicts()
    
    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"\nReal Faculty Conflicts: {faculty_count}")
    print(f"Real Room Conflicts: {room_count}")
    
    if faculty_count == 0 and room_count == 0:
        print("\n✅ ALL REAL CONFLICTS RESOLVED!")
    else:
        print("\n[WARNING] REAL CONFLICTS FOUND - See details above")
    
    print("="*80)


if __name__ == "__main__":
    main()

