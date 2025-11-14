#!/usr/bin/env python3
"""
Check unique core courses (no duplicates)
"""

from modules_v2.phase1_data_validation_v2 import read_course_data, filter_courses, classify_courses

def main():
    courses = read_course_data()
    filtered = filter_courses(courses)
    classification = classify_courses(filtered)
    
    core_courses = classification['core_courses']
    
    # Get unique core courses by semester
    by_semester = {}
    for course in core_courses:
        if str(course.code) != 'nan':
            if course.semester not in by_semester:
                by_semester[course.semester] = set()
            by_semester[course.semester].add(course.code)
    
    print('=== UNIQUE CORE COURSES (NO DUPLICATES) ===')
    total_unique = sum(len(codes) for codes in by_semester.values())
    print(f'Total unique core courses: {total_unique}')
    print()
    
    for sem in sorted(by_semester.keys()):
        codes = sorted(by_semester[sem])
        print(f'Semester {sem}: {len(codes)} unique core courses')
        for code in codes:
            # Find first occurrence of this course
            course_info = next(c for c in core_courses if c.code == code)
            instructor = course_info.instructors[0] if course_info.instructors else "TBD"
            print(f'  - {code}: {course_info.name} ({course_info.credits}cr, {instructor})')
        print()
    
    # Show duplicates
    from collections import Counter
    course_code_counts = Counter(course.code for course in core_courses if str(course.code) != 'nan')
    duplicates = {code: count for code, count in course_code_counts.items() if count > 1}
    
    print('=== DUPLICATE CORE COURSES ===')
    for code, count in duplicates.items():
        print(f'{code}: appears {count} times')

if __name__ == "__main__":
    main()

