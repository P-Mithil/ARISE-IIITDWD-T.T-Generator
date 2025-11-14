"""
Debug script to check Phase 8 room assignment keys
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase7_remaining_courses import run_phase7
from modules_v2.phase8_classroom_assignment import run_phase8
from generate_24_sheets import map_corrected_schedule_to_sessions

# Run all phases
print("Running phases...")
courses, classrooms, sections = run_phase1()
elective_baskets, elective_sessions = run_phase3(courses, sections)
phase4_schedule = run_phase4_corrected(courses, sections, classrooms)
combined_sessions = map_corrected_schedule_to_sessions(phase4_schedule, sections, ['PRE', 'POST'], courses, classrooms)
phase5_sessions = run_phase5(courses, sections, classrooms, elective_sessions, combined_sessions)
phase7_sessions = run_phase7(courses, sections, classrooms, {}, {}, combined_sessions)

# Run Phase 8
room_assignments = run_phase8(phase5_sessions, phase7_sessions, combined_sessions, courses, sections, classrooms)

print("\n" + "="*80)
print("PHASE 8 ROOM ASSIGNMENT KEYS")
print("="*80)
print(f"Total room assignments: {len(room_assignments)}")
print("\nSample keys (first 10):")
for i, key in enumerate(list(room_assignments.keys())[:10]):
    course_code, section, period = key
    assignment = room_assignments[key]
    print(f"  {i+1}. Key: {key}")
    print(f"     Course: {course_code}, Section: {section}, Period: {period}")
    print(f"     Classroom: {assignment.get('classroom', 'None')}")
    print(f"     Labs: {assignment.get('labs', [])}")
    print()

# Check for CS161 specifically
print("\nCS161 assignments:")
for key in room_assignments.keys():
    if key[0] == 'CS161':
        print(f"  {key}: {room_assignments[key]}")

# Check for courses with labs
print("\nCourses with lab assignments:")
for key, assignment in room_assignments.items():
    if assignment.get('labs'):
        course_code, section, period = key
        print(f"  {course_code} ({section}, {period}): {assignment['labs']}")

print("\n" + "="*80)
print("VERIFICATION TABLE LOOKUP FORMAT")
print("="*80)
print("For CSE-A Sem1 PreMid, CS161:")
print(f"  Lookup key: {('CS161', 'CSE-A-Sem1', 'PRE')}")
print(f"  In room_assignments: {('CS161', 'CSE-A-Sem1', 'PRE') in room_assignments}")

# Check what keys exist for CS161
print("\nAll keys for CS161:")
for key in room_assignments.keys():
    if 'CS161' in str(key):
        print(f"  {key}")




