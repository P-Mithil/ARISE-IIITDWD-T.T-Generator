#!/usr/bin/env python3
"""
Debug the exact filtering logic to understand why wrong courses are showing up.
"""

import sys
import os
sys.path.append('.')

def debug_filtering_logic():
    """Debug the filtering logic step by step"""
    
    print("=== DEBUGGING FILTERING LOGIC ===")
    
    # Simulate the filtering logic for ECE-A Sem1 PostMid
    section = "ECE-A"
    semester = 1
    period = "PostMid"
    section_dept = section.split('-')[0]  # Should be "ECE"
    
    print(f"Section: {section}")
    print(f"Semester: {semester}")
    print(f"Period: {period}")
    print(f"Section Department: {section_dept}")
    
    # Simulate course_counts (what would be populated from Phase 5 sessions)
    course_counts = {
        'CS161': {'total': 3, 'lectures': 3, 'tutorials': 0, 'labs': 0},
        'nan': {'total': 2, 'lectures': 2, 'tutorials': 0, 'labs': 0}  # Economics/IET
    }
    
    print(f"\nCourse counts (from Phase 5 sessions): {course_counts}")
    
    # Simulate the courses list (what would be passed to write_verification_table)
    # This would contain ALL course instances from the data
    simulated_courses = [
        {'code': 'CS161', 'department': 'CSE', 'semester': 1, 'name': 'Problem Solving'},
        {'code': 'CS161', 'department': 'DSAI', 'semester': 1, 'name': 'Problem Solving'},
        {'code': 'CS161', 'department': 'ECE', 'semester': 1, 'name': 'Problem Solving'},
        {'code': 'nan', 'department': 'ECE', 'semester': 1, 'name': 'Economics/IET'},
        {'code': 'HS161', 'department': 'CSE', 'semester': 1, 'name': 'English Language'},
    ]
    
    print(f"\nSimulated courses list:")
    for course in simulated_courses:
        print(f"  {course['code']} - {course['department']} - {course['name']}")
    
    # Apply the filtering logic
    print(f"\nApplying filtering logic:")
    relevant_courses = []
    combined_course_codes = ['DS161', 'EC161', 'MA161', 'MA162', 'MA261', 'MA262']
    
    for course in simulated_courses:
        course_code = course['code']
        course_dept = course['department']
        
        print(f"\nChecking course: {course_code} ({course_dept})")
        
        # Check conditions
        semester_match = course['semester'] == semester
        scheduled = course_code in course_counts
        not_combined = course_code not in combined_course_codes
        dept_match = course_dept == section_dept
        
        print(f"  Semester match ({course['semester']} == {semester}): {semester_match}")
        print(f"  Scheduled ({course_code} in course_counts): {scheduled}")
        print(f"  Not combined ({course_code} not in {combined_course_codes}): {not_combined}")
        print(f"  Department match ({course_dept} == {section_dept}): {dept_match}")
        
        if semester_match and scheduled and not_combined and dept_match:
            relevant_courses.append(course)
            print(f"  -> INCLUDED")
        else:
            print(f"  -> EXCLUDED")
    
    print(f"\nFinal relevant courses:")
    for course in relevant_courses:
        print(f"  {course['code']} - {course['department']} - {course['name']}")
    
    print(f"\nExpected result:")
    print(f"  Should show: CS161 (ECE), nan (ECE)")
    print(f"  Should NOT show: CS161 (CSE), CS161 (DSAI), HS161 (CSE)")

if __name__ == "__main__":
    debug_filtering_logic()


