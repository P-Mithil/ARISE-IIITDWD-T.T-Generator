#!/usr/bin/env python3
"""
Debug Phase 5 to see what courses are being found
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import run_phase1
from modules_v2.phase3_elective_baskets_v2 import run_phase3
from modules_v2.phase4_combined_classes_v2_corrected import run_phase4_corrected
from modules_v2.phase5_core_courses import run_phase5

def debug_phase5():
    print("=== DEBUGGING PHASE 5 ===")
    
    # Load data
    courses, classrooms, statistics = run_phase1()
    print(f"Total courses loaded: {len(courses)}")
    
    # Check HS123 specifically
    hs123_courses = [c for c in courses if c.code == 'HS123']
    print(f"\nHS123 courses found: {len(hs123_courses)}")
    for course in hs123_courses:
        print(f"  - {course.code}: {course.name} - {course.credits} credits - {course.department} Sem{course.semester}")
        print(f"    is_elective: {course.is_elective}")
        print(f"    is_combined: {course.is_combined}")
        print(f"    instructors: {course.instructors}")
    
    # Check what Phase 5 would find
    print(f"\n=== PHASE 5 FILTERING ===")
    phase5_courses = []
    seen = {}
    
    for course in courses:
        print(f"Checking {course.code}: elective={course.is_elective}, credits={course.credits}, combined={course.is_combined}")
        
        # Must be core (not elective)
        if course.is_elective:
            print(f"  -> SKIPPED: is elective")
            continue
        
        # Must have >2 credits
        if course.credits <= 2:
            print(f"  -> SKIPPED: credits <= 2")
            continue
        
        # Must not be combined
        if course.is_combined:
            print(f"  -> SKIPPED: is combined")
            continue
        
        # Deduplicate
        key = (course.code, course.department, course.semester, course.credits)
        if key not in seen:
            seen[key] = course
            phase5_courses.append(course)
            print(f"  -> INCLUDED: {course.code} ({course.name}) - {course.credits} credits - {course.department} Sem{course.semester}")
        else:
            print(f"  -> SKIPPED: duplicate")
    
    print(f"\nPhase 5 found {len(phase5_courses)} courses:")
    for course in phase5_courses:
        print(f"  - {course.code}: {course.name} - {course.credits} credits - {course.department} Sem{course.semester}")

if __name__ == "__main__":
    debug_phase5()