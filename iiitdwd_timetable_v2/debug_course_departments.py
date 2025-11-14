#!/usr/bin/env python3
"""
Debug script to check course departments and filtering logic.
"""

import sys
import os
sys.path.append('.')

from modules_v2.phase1_data_validation import load_courses

def debug_course_departments():
    """Debug course departments and filtering"""
    
    print("=== DEBUGGING COURSE DEPARTMENTS ===")
    
    # Load courses
    courses = load_courses("DATA/INPUT/course_data.xlsx")
    
    # Check Phase 5 courses specifically
    phase5_courses = []
    for course in courses:
        if (not course.is_elective and 
            course.credits > 2 and 
            not course.is_combined):
            phase5_courses.append(course)
    
    print(f"Found {len(phase5_courses)} Phase 5 courses:")
    
    for course in phase5_courses:
        print(f"  {course.code} - {course.name} - {course.credits} credits - Dept: '{course.department}' - Sem: {course.semester}")
    
    # Test the filtering logic for specific sections
    test_sections = [
        ("CSE-A-Sem1", "CSE", 1),
        ("DSAI-A-Sem5", "DSAI", 5),
        ("ECE-A-Sem1", "ECE", 1)
    ]
    
    for section, expected_dept, semester in test_sections:
        print(f"\n--- Testing section: {section} ---")
        section_dept = section.split('-')[0]
        print(f"Section department: {section_dept}")
        
        relevant_courses = []
        for course in phase5_courses:
            if course.semester == semester:
                course_dept = getattr(course, 'department', '')
                print(f"  Course {course.code}: dept='{course_dept}', match={course_dept == section_dept}")
                
                if course_dept == section_dept:
                    relevant_courses.append(course.code)
        
        print(f"Relevant courses for {section}: {relevant_courses}")

if __name__ == "__main__":
    debug_course_departments()
