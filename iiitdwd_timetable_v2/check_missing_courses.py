"""
Check which courses should be scheduled but aren't
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase5_core_courses import run_phase5
from modules_v2.phase7_remaining_courses import identify_phase7_courses
from utils.data_models import Section

# Load courses
courses, classrooms, _ = run_phase1()

# Create sections
sections = []
for s in [1, 3, 5]:
    sections.extend([
        Section('CSE', 1, 'A', s, 30),
        Section('CSE', 1, 'B', s, 30),
        Section('DSAI', 2, 'A', s, 30),
        Section('ECE', 2, 'A', s, 30)
    ])

# Check Phase 5 courses (>2 credits, not elective, not combined)
print("=" * 80)
print("PHASE 5 COURSES (>2 credits, not elective, not combined)")
print("=" * 80)
phase5_courses = []
for course in courses:
    if (not course.is_elective and 
        course.credits > 2 and 
        not course.is_combined):
        phase5_courses.append(course)
        print(f"{course.code} - {course.name} ({course.department}, Sem{course.semester}) - {course.credits}cr")

print(f"\nTotal Phase 5 courses: {len(phase5_courses)}")

# Check Phase 7 courses (<=2 credits, not elective, not in Phase 4)
print("\n" + "=" * 80)
print("PHASE 7 COURSES (<=2 credits, not elective, not in Phase 4)")
print("=" * 80)
within_group, non_combined = identify_phase7_courses(courses, sections, [])

all_phase7 = []
for group in within_group:
    all_phase7.append(group[0])
all_phase7.extend(non_combined)

for course in all_phase7:
    print(f"{course.code} - {course.name} ({course.department}, Sem{course.semester}) - {course.credits}cr")

print(f"\nTotal Phase 7 courses: {len(all_phase7)}")

# Check unsatisfied course codes
unsatisfied_codes = ['CS261', 'HS261', 'EC251', 'CS463', 'CS308', 'DS301', 'DA261', 'EC303', 'EC264', 'EC262', 'HS101']
print("\n" + "=" * 80)
print("CHECKING UNSATISFIED COURSES")
print("=" * 80)
for code in unsatisfied_codes:
    matches = [c for c in courses if c.code == code]
    if matches:
        c = matches[0]
        print(f"{code}: credits={c.credits}, is_elective={c.is_elective}, dept={c.department}, sem={c.semester}, is_combined={c.is_combined}")
        if c.credits > 2 and not c.is_elective and not c.is_combined:
            print(f"  -> Should be in Phase 5")
        elif c.credits <= 2 and not c.is_elective:
            print(f"  -> Should be in Phase 7")
        elif c.is_elective:
            print(f"  -> Is elective (should be in elective basket)")
    else:
        print(f"{code}: NOT FOUND")


