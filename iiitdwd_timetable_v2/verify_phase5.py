#!/usr/bin/env python3
"""
Phase 5 Verification Script
Verifies LTPSC logic, room allocation, day restrictions, and conflict detection
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase5_core_courses import run_phase5, parse_ltpsc, calculate_slots_needed
from utils.data_models import Course, Section, ClassRoom, TimeBlock
from datetime import time

def verify_ltpsc_parsing():
    """Verify LTPSC parsing logic"""
    print("=== VERIFYING LTPSC PARSING ===")
    
    test_cases = [
        ("3-1-2-0-4", {"L": 3, "T": 1, "P": 2}),
        ("2-0-4-0-3", {"L": 2, "T": 0, "P": 4}),
        ("4-1-0-0-4", {"L": 4, "T": 1, "P": 0}),
        ("2-1-2-0-3", {"L": 2, "T": 1, "P": 2}),
    ]
    
    all_passed = True
    for ltpsc_str, expected in test_cases:
        result = parse_ltpsc(ltpsc_str)
        if result == expected:
            print(f"[OK] {ltpsc_str} -> {result}")
        else:
            print(f"[FAIL] {ltpsc_str} -> {result} (expected {expected})")
            all_passed = False
    
    return all_passed

def verify_slot_calculation():
    """Verify slot calculation logic"""
    print("\n=== VERIFYING SLOT CALCULATION ===")
    
    test_cases = [
        ("3-1-2-0-4", {"lectures": 2, "tutorials": 1, "practicals": 1, "total": 4}),
        ("2-0-4-0-3", {"lectures": 1, "tutorials": 0, "practicals": 2, "total": 3}),
        ("4-1-0-0-4", {"lectures": 2, "tutorials": 1, "practicals": 0, "total": 3}),
        ("2-1-2-0-3", {"lectures": 1, "tutorials": 1, "practicals": 1, "total": 3}),
    ]
    
    all_passed = True
    for ltpsc_str, expected in test_cases:
        result = calculate_slots_needed(ltpsc_str)
        if result == expected:
            print(f"[OK] {ltpsc_str} -> {result}")
        else:
            print(f"[FAIL] {ltpsc_str} -> {result} (expected {expected})")
            all_passed = False
    
    return all_passed

def verify_phase5_scheduling():
    """Verify Phase 5 scheduling with real data"""
    print("\n=== VERIFYING PHASE 5 SCHEDULING ===")
    
    # Run all phases to get data
    print("Running all phases...")
    courses, classrooms, statistics = run_phase1()
    
    # Create sections based on the data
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
    
    elective_baskets, elective_sessions = run_phase3(courses, sections)
    combined_sessions = run_phase4_corrected(courses, sections)
    
    # Run Phase 5
    print("Running Phase 5...")
    phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
    
    print(f"Phase 5 sessions scheduled: {len(phase5_sessions)}")
    
    # Verify session types
    lecture_count = sum(1 for s in phase5_sessions if s.kind == "L")
    tutorial_count = sum(1 for s in phase5_sessions if s.kind == "T")
    practical_count = sum(1 for s in phase5_sessions if s.kind == "P")
    
    print(f"Lectures: {lecture_count}")
    print(f"Tutorials: {tutorial_count}")
    print(f"Practicals: {practical_count}")
    
    # Verify day restrictions
    print("\n=== VERIFYING DAY RESTRICTIONS ===")
    
    # Group sessions by course and section
    course_sessions = {}
    for session in phase5_sessions:
        key = f"{session.course_code}_{session.section}_{session.period}"
        if key not in course_sessions:
            course_sessions[key] = []
        course_sessions[key].append(session)
    
    day_restriction_violations = 0
    for key, sessions in course_sessions.items():
        # Check lectures and tutorials are on different days
        lecture_days = set()
        tutorial_days = set()
        
        for session in sessions:
            if session.kind == "L":
                lecture_days.add(session.block.day)
            elif session.kind == "T":
                tutorial_days.add(session.block.day)
        
        # Check for overlaps between lecture and tutorial days
        if lecture_days and tutorial_days:
            overlap = lecture_days.intersection(tutorial_days)
            if overlap:
                print(f"[FAIL] {key}: Lecture and tutorial on same day: {overlap}")
                day_restriction_violations += 1
            else:
                print(f"[OK] {key}: Lectures on {lecture_days}, Tutorials on {tutorial_days}")
    
    # Verify room assignments
    print("\n=== VERIFYING ROOM ASSIGNMENTS ===")
    
    room_assignments = {}
    for session in phase5_sessions:
        if session.room:
            if session.room not in room_assignments:
                room_assignments[session.room] = []
            room_assignments[session.room].append(session)
    
    print(f"Rooms used: {len(room_assignments)}")
    for room, sessions in room_assignments.items():
        print(f"  {room}: {len(sessions)} sessions")
    
    # Verify lab assignments for practicals
    lab_sessions = [s for s in phase5_sessions if s.kind == "P"]
    lab_rooms = set(s.room for s in lab_sessions if s.room)
    print(f"Lab rooms used: {lab_rooms}")
    
    # Check for conflicts
    print("\n=== VERIFYING CONFLICTS ===")
    
    conflict_count = 0
    for i, session1 in enumerate(phase5_sessions):
        for j, session2 in enumerate(phase5_sessions[i+1:], i+1):
            if (session1.section == session2.section and 
                session1.period == session2.period and
                session1.block.overlaps(session2.block)):
                print(f"[FAIL] Conflict: {session1.course_code} vs {session2.course_code} at {session1.block}")
                conflict_count += 1
    
    print(f"Conflicts found: {conflict_count}")
    
    # Summary
    print("\n=== PHASE 5 VERIFICATION SUMMARY ===")
    print(f"Total sessions: {len(phase5_sessions)}")
    print(f"Day restriction violations: {day_restriction_violations}")
    print(f"Conflicts: {conflict_count}")
    print(f"Rooms used: {len(room_assignments)}")
    print(f"Lab rooms: {len(lab_rooms)}")
    
    success = (day_restriction_violations == 0 and conflict_count == 0)
    if success:
        print("[OK] Phase 5 verification: PASSED")
    else:
        print("[FAIL] Phase 5 verification: FAILED")
    
    return success

def main():
    print("=== PHASE 5 COMPREHENSIVE VERIFICATION ===")
    
    # Test LTPSC parsing
    ltpsc_ok = verify_ltpsc_parsing()
    
    # Test slot calculation
    slots_ok = verify_slot_calculation()
    
    # Test Phase 5 scheduling
    scheduling_ok = verify_phase5_scheduling()
    
    print("\n=== FINAL RESULTS ===")
    print(f"LTPSC Parsing: {'[OK] PASS' if ltpsc_ok else '[FAIL] FAIL'}")
    print(f"Slot Calculation: {'[OK] PASS' if slots_ok else '[FAIL] FAIL'}")
    print(f"Phase 5 Scheduling: {'[OK] PASS' if scheduling_ok else '[FAIL] FAIL'}")
    
    overall_success = ltpsc_ok and slots_ok and scheduling_ok
    print(f"\nOverall Phase 5 Verification: {'[OK] ALL PASSED' if overall_success else '[FAIL] SOME FAILED'}")
    
    return overall_success

if __name__ == "__main__":
    main()
