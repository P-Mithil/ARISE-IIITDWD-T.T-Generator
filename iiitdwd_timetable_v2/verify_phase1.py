#!/usr/bin/env python3
"""
Verification script for Phase 1 data validation
"""

import sys
import os
from collections import defaultdict

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules_v2.phase1_data_validation_v2 import read_course_data, read_classroom_data, filter_courses, classify_courses

def verify_course_data():
    """Verify course data parsing and classification"""
    print("=== VERIFYING COURSE DATA ===\n")
    
    # Read data
    courses = read_course_data()
    filtered_courses = filter_courses(courses)
    classification = classify_courses(filtered_courses)
    
    print(f"Total courses loaded: {len(courses)}")
    print(f"Filtered courses: {len(filtered_courses)}")
    print()
    
    # Verify instructor parsing
    print("=== INSTRUCTOR PARSING VERIFICATION ===")
    multi_instructor_courses = [c for c in filtered_courses if c.num_faculty > 1]
    print(f"Courses with multiple instructors: {len(multi_instructor_courses)}")
    
    for course in multi_instructor_courses[:5]:  # Show first 5
        print(f"  {course.code}: {course.instructors} ({course.num_faculty} faculty)")
    print()
    
    # Verify combined courses
    print("=== COMBINED COURSES VERIFICATION ===")
    combined_courses = classification['combined_courses']
    print(f"Total combined courses: {len(combined_courses)}")
    
    for course in combined_courses:
        print(f"  {course.code} ({course.name}): {course.credits}cr, {course.instructors[0]}")
    print()
    
    # Verify by semester
    print("=== COURSES BY SEMESTER ===")
    by_semester = defaultdict(list)
    for course in filtered_courses:
        by_semester[course.semester].append(course)
    
    for sem in sorted(by_semester.keys()):
        courses_in_sem = by_semester[sem]
        core_count = len([c for c in courses_in_sem if not c.is_elective])
        elective_count = len([c for c in courses_in_sem if c.is_elective])
        combined_count = len([c for c in courses_in_sem if c.is_combined])
        
        print(f"Semester {sem}: {len(courses_in_sem)} total ({core_count} core, {elective_count} electives, {combined_count} combined)")
    
    print()
    
    # Check for data issues
    print("=== DATA ISSUES CHECK ===")
    issues = []
    
    # Check for missing instructors
    no_instructors = [c for c in filtered_courses if len(c.instructors) == 0]
    if no_instructors:
        issues.append(f"{len(no_instructors)} courses with no instructors")
    
    # Check for invalid credits
    invalid_credits = [c for c in filtered_courses if c.credits <= 0]
    if invalid_credits:
        issues.append(f"{len(invalid_credits)} courses with invalid credits")
    
    # Check for combined courses with multiple instructors
    invalid_combined = [c for c in combined_courses if c.num_faculty > 1]
    if invalid_combined:
        issues.append(f"{len(invalid_combined)} 'combined' courses with multiple instructors")
    
    if issues:
        print("Issues found:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("No data issues found!")
    
    print()

def verify_classroom_data():
    """Verify classroom data"""
    print("=== VERIFYING CLASSROOM DATA ===\n")
    
    classrooms = read_classroom_data()
    
    print(f"Total classrooms: {len(classrooms)}")
    
    # Group by type
    by_type = defaultdict(list)
    for room in classrooms:
        by_type[room.room_type].append(room)
    
    for room_type, rooms in by_type.items():
        capacities = [r.capacity for r in rooms]
        print(f"{room_type}s: {len(rooms)} (capacity range: {min(capacities)}-{max(capacities)})")
    
    # Find large rooms
    large_rooms = [r for r in classrooms if r.capacity >= 200]
    print(f"\nLarge rooms (200+ capacity): {len(large_rooms)}")
    for room in large_rooms:
        print(f"  {room.room_number}: {room.capacity} capacity")
    
    print()

def main():
    """Main verification function"""
    print("IIIT Dharwad Timetable Generator v2 - Phase 1 Verification")
    print("=" * 60)
    
    try:
        verify_course_data()
        verify_classroom_data()
        
        print("=" * 60)
        print("Verification completed successfully!")
        
    except Exception as e:
        print(f"Error during verification: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())

