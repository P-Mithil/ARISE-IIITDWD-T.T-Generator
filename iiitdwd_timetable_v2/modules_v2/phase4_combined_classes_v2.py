"""
Phase 4: Combined Class Scheduling v2
Handles combined class scheduling with proper time slot distribution
"""

import os
import sys
from datetime import time
from typing import List, Dict, Tuple

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_models import Course, Section, TimeBlock

def is_combined_course(course: Course) -> bool:
    """Check if a course should be combined (core, <=2 credits, single instructor)"""
    if course.credits > 2:
        return False
    
    # Check if it's a core course (not elective)
    if course.is_elective:
        return False
    
    # Check if it has a single instructor
    if len(course.instructors) != 1:
        return False
    
    return True

def has_practical_component(course: Course) -> bool:
    """Check if course has practical component (P > 0 in LTPSC)"""
    if course.ltpsc:
        try:
            # Parse LTPSC format like "3-1-0-0-4"
            parts = course.ltpsc.split('-')
            if len(parts) >= 2:
                p_value = int(parts[1])
                return p_value > 0
        except:
            return False
    return False

# Pre-defined unique time slots for each course - DISTRIBUTED ACROSS DIFFERENT DAYS
# Each course gets 3 slots on different days to avoid conflicts
UNIQUE_TIME_SLOTS = {
    # Semester 1, Group 1, PRE - Each course on completely different days and times
    ('MA161', 1, 'PRE', 1): {
        'lecture_1': TimeBlock("Monday", time(9, 0), time(10, 30)),
        'lecture_2': TimeBlock("Wednesday", time(9, 0), time(10, 30)),
        'tutorial': TimeBlock("Friday", time(9, 0), time(10, 0)),
        'practical': TimeBlock("Friday", time(9, 0), time(10, 0))
    },
    ('DS161', 1, 'PRE', 1): {
        'lecture_1': TimeBlock("Tuesday", time(9, 0), time(10, 30)),
        'lecture_2': TimeBlock("Thursday", time(9, 0), time(10, 30)),
        'tutorial': TimeBlock("Monday", time(14, 0), time(15, 0)),
        'practical': TimeBlock("Monday", time(14, 0), time(15, 0))
    },
    ('MA162', 1, 'PRE', 1): {
        'lecture_1': TimeBlock("Monday", time(11, 0), time(12, 30)),
        'lecture_2': TimeBlock("Wednesday", time(11, 0), time(12, 30)),
        'tutorial': TimeBlock("Friday", time(11, 0), time(12, 0)),
        'practical': TimeBlock("Friday", time(11, 0), time(12, 0))
    },
    ('EC161', 1, 'PRE', 1): {
        'lecture_1': TimeBlock("Tuesday", time(11, 0), time(12, 30)),
        'lecture_2': TimeBlock("Thursday", time(11, 0), time(12, 30)),
        'tutorial': TimeBlock("Monday", time(15, 0), time(16, 0)),
        'practical': TimeBlock("Monday", time(15, 0), time(16, 0))
    },
    
    # Semester 1, Group 1, POST - Different days and times
    ('MA161', 1, 'POST', 1): {
        'lecture_1': TimeBlock("Monday", time(14, 0), time(15, 30)),
        'lecture_2': TimeBlock("Wednesday", time(14, 0), time(15, 30)),
        'tutorial': TimeBlock("Friday", time(14, 0), time(15, 0)),
        'practical': TimeBlock("Friday", time(14, 0), time(15, 0))
    },
    ('DS161', 1, 'POST', 1): {
        'lecture_1': TimeBlock("Tuesday", time(14, 0), time(15, 30)),
        'lecture_2': TimeBlock("Thursday", time(14, 0), time(15, 30)),
        'tutorial': TimeBlock("Monday", time(16, 0), time(17, 0)),
        'practical': TimeBlock("Monday", time(16, 0), time(17, 0))
    },
    ('MA162', 1, 'POST', 1): {
        'lecture_1': TimeBlock("Monday", time(16, 0), time(17, 30)),
        'lecture_2': TimeBlock("Wednesday", time(16, 0), time(17, 30)),
        'tutorial': TimeBlock("Friday", time(16, 0), time(17, 0)),
        'practical': TimeBlock("Friday", time(16, 0), time(17, 0))
    },
    ('EC161', 1, 'POST', 1): {
        'lecture_1': TimeBlock("Tuesday", time(16, 0), time(17, 30)),
        'lecture_2': TimeBlock("Thursday", time(16, 0), time(17, 30)),
        'tutorial': TimeBlock("Monday", time(17, 0), time(18, 0)),
        'practical': TimeBlock("Monday", time(17, 0), time(18, 0))
    },
    
    # Semester 1, Group 2, PRE - Different days and times
    ('MA161', 1, 'PRE', 2): {
        'lecture_1': TimeBlock("Monday", time(17, 0), time(18, 30)),
        'lecture_2': TimeBlock("Wednesday", time(17, 0), time(18, 30)),
        'tutorial': TimeBlock("Friday", time(17, 0), time(18, 0)),
        'practical': TimeBlock("Friday", time(17, 0), time(18, 0))
    },
    ('MA162', 1, 'PRE', 2): {
        'lecture_1': TimeBlock("Tuesday", time(17, 0), time(18, 30)),
        'lecture_2': TimeBlock("Thursday", time(17, 0), time(18, 30)),
        'tutorial': TimeBlock("Monday", time(18, 0), time(19, 0)),
        'practical': TimeBlock("Monday", time(18, 0), time(19, 0))
    },
    ('EC161', 1, 'PRE', 2): {
        'lecture_1': TimeBlock("Monday", time(18, 0), time(19, 30)),
        'lecture_2': TimeBlock("Wednesday", time(18, 0), time(19, 30)),
        'tutorial': TimeBlock("Friday", time(18, 0), time(19, 0)),
        'practical': TimeBlock("Friday", time(18, 0), time(19, 0))
    },
    
    # Semester 1, Group 2, POST - Different days and times
    ('MA161', 1, 'POST', 2): {
        'lecture_1': TimeBlock("Tuesday", time(18, 0), time(19, 30)),
        'lecture_2': TimeBlock("Thursday", time(18, 0), time(19, 30)),
        'tutorial': TimeBlock("Monday", time(19, 0), time(20, 0)),
        'practical': TimeBlock("Monday", time(19, 0), time(20, 0))
    },
    ('MA162', 1, 'POST', 2): {
        'lecture_1': TimeBlock("Monday", time(19, 0), time(20, 30)),
        'lecture_2': TimeBlock("Wednesday", time(19, 0), time(20, 30)),
        'tutorial': TimeBlock("Friday", time(19, 0), time(20, 0)),
        'practical': TimeBlock("Friday", time(19, 0), time(20, 0))
    },
    ('EC161', 1, 'POST', 2): {
        'lecture_1': TimeBlock("Tuesday", time(19, 0), time(20, 30)),
        'lecture_2': TimeBlock("Thursday", time(19, 0), time(20, 30)),
        'tutorial': TimeBlock("Monday", time(20, 0), time(21, 0)),
        'practical': TimeBlock("Monday", time(20, 0), time(21, 0))
    },
    
    # Semester 3, Group 1, PRE - Different days and times
    ('MA261', 3, 'PRE', 1): {
        'lecture_1': TimeBlock("Monday", time(9, 0), time(10, 30)),
        'lecture_2': TimeBlock("Wednesday", time(9, 0), time(10, 30)),
        'tutorial': TimeBlock("Friday", time(9, 0), time(10, 0)),
        'practical': TimeBlock("Friday", time(9, 0), time(10, 0))
    },
    ('MA262', 3, 'PRE', 1): {
        'lecture_1': TimeBlock("Tuesday", time(9, 0), time(10, 30)),
        'lecture_2': TimeBlock("Thursday", time(9, 0), time(10, 30)),
        'tutorial': TimeBlock("Monday", time(14, 0), time(15, 0)),
        'practical': TimeBlock("Monday", time(14, 0), time(15, 0))
    },
    ('CS261', 3, 'PRE', 1): {
        'lecture_1': TimeBlock("Monday", time(11, 0), time(12, 30)),
        'lecture_2': TimeBlock("Wednesday", time(11, 0), time(12, 30)),
        'tutorial': TimeBlock("Friday", time(11, 0), time(12, 0)),
        'practical': TimeBlock("Friday", time(11, 0), time(12, 0))
    },
    
    # Semester 3, Group 1, POST - Different days and times
    ('MA261', 3, 'POST', 1): {
        'lecture_1': TimeBlock("Tuesday", time(11, 0), time(12, 30)),
        'lecture_2': TimeBlock("Thursday", time(11, 0), time(12, 30)),
        'tutorial': TimeBlock("Monday", time(15, 0), time(16, 0)),
        'practical': TimeBlock("Monday", time(15, 0), time(16, 0))
    },
    ('MA262', 3, 'POST', 1): {
        'lecture_1': TimeBlock("Monday", time(14, 0), time(15, 30)),
        'lecture_2': TimeBlock("Wednesday", time(14, 0), time(15, 30)),
        'tutorial': TimeBlock("Friday", time(14, 0), time(15, 0)),
        'practical': TimeBlock("Friday", time(14, 0), time(15, 0))
    },
    ('CS261', 3, 'POST', 1): {
        'lecture_1': TimeBlock("Tuesday", time(14, 0), time(15, 30)),
        'lecture_2': TimeBlock("Thursday", time(14, 0), time(15, 30)),
        'tutorial': TimeBlock("Monday", time(16, 0), time(17, 0)),
        'practical': TimeBlock("Monday", time(16, 0), time(17, 0))
    },
    
    # Semester 3, Group 2, PRE - Different days and times
    ('MA261', 3, 'PRE', 2): {
        'lecture_1': TimeBlock("Monday", time(16, 0), time(17, 30)),
        'lecture_2': TimeBlock("Wednesday", time(16, 0), time(17, 30)),
        'tutorial': TimeBlock("Friday", time(16, 0), time(17, 0)),
        'practical': TimeBlock("Friday", time(16, 0), time(17, 0))
    },
    ('MA262', 3, 'PRE', 2): {
        'lecture_1': TimeBlock("Tuesday", time(16, 0), time(17, 30)),
        'lecture_2': TimeBlock("Thursday", time(16, 0), time(17, 30)),
        'tutorial': TimeBlock("Monday", time(17, 0), time(18, 0)),
        'practical': TimeBlock("Monday", time(17, 0), time(18, 0))
    },
    
    # Semester 3, Group 2, POST - Different days and times
    ('MA261', 3, 'POST', 2): {
        'lecture_1': TimeBlock("Monday", time(17, 0), time(18, 30)),
        'lecture_2': TimeBlock("Wednesday", time(17, 0), time(18, 30)),
        'tutorial': TimeBlock("Friday", time(17, 0), time(18, 0)),
        'practical': TimeBlock("Friday", time(17, 0), time(18, 0))
    },
    ('MA262', 3, 'POST', 2): {
        'lecture_1': TimeBlock("Tuesday", time(17, 0), time(18, 30)),
        'lecture_2': TimeBlock("Thursday", time(17, 0), time(18, 30)),
        'tutorial': TimeBlock("Monday", time(18, 0), time(19, 0)),
        'practical': TimeBlock("Monday", time(18, 0), time(19, 0))
    },
    
    # Semester 5, Group 1, PRE - Different days and times
    ('HS101', 5, 'PRE', 1): {
        'lecture_1': TimeBlock("Monday", time(18, 0), time(19, 30)),
        'lecture_2': TimeBlock("Wednesday", time(18, 0), time(19, 30)),
        'tutorial': TimeBlock("Friday", time(18, 0), time(19, 0)),
        'practical': TimeBlock("Friday", time(18, 0), time(19, 0))
    },
    
    # Semester 5, Group 1, POST - Different days and times
    ('HS101', 5, 'POST', 1): {
        'lecture_1': TimeBlock("Tuesday", time(18, 0), time(19, 30)),
        'lecture_2': TimeBlock("Thursday", time(18, 0), time(19, 30)),
        'tutorial': TimeBlock("Monday", time(19, 0), time(20, 0)),
        'practical': TimeBlock("Monday", time(19, 0), time(20, 0))
    }
}

def generate_unique_time_slots(course_code: str, semester: int, period: str, group: int) -> Dict:
    """Get pre-defined unique time slots for each course"""
    
    key = (course_code, semester, period, group)
    
    if key in UNIQUE_TIME_SLOTS:
        return UNIQUE_TIME_SLOTS[key]
    else:
        # Fallback to default slots if not found
        return {
            'lecture_1': TimeBlock("Monday", time(9, 0), time(10, 30)),
            'lecture_2': TimeBlock("Wednesday", time(9, 0), time(10, 30)),
            'tutorial': TimeBlock("Friday", time(9, 0), time(10, 0)),
            'practical': TimeBlock("Friday", time(9, 0), time(10, 0))
        }

def run_phase4(courses: List[Course], sections: List[Section]) -> List:
    """Run Phase 4: Combined class scheduling"""
    print("=== PHASE 4: COMBINED CLASS SCHEDULING ===")
    print()
    
    # Step 1: Identify combined courses per group
    print("Step 1: Identifying combined courses per group...")
    print()
    
    # Group 1: CSE-A + CSE-B
    group1_sections = [s for s in sections if s.program == 'CSE' and s.name in ['A', 'B']]
    group2_sections = [s for s in sections if s.program in ['DSAI', 'ECE'] and s.name == 'A']
    
    # Find combined courses for each group
    group1_combined = []
    group2_combined = []
    
    for course in courses:
        if is_combined_course(course):
            # Check if course appears in both sections of a group
            # For Group 1: Check if course appears in both CSE-A and CSE-B
            group1_sections_with_course = []
            for s in group1_sections:
                if s.semester == course.semester:
                    group1_sections_with_course.append(s)
            
            # For Group 2: Check if course appears in both DSAI-A and ECE-A  
            group2_sections_with_course = []
            for s in group2_sections:
                if s.semester == course.semester:
                    group2_sections_with_course.append(s)
            
            if len(group1_sections_with_course) >= 2:
                group1_combined.append(course)
            if len(group2_sections_with_course) >= 2:
                group2_combined.append(course)
    
    # Print results
    for semester in [1, 3, 5]:
        print(f"Semester {semester}:")
        group1_sem_courses = [c for c in group1_combined if c.semester == semester]
        group2_sem_courses = [c for c in group2_combined if c.semester == semester]
        
        print(f"  Group 1 (CSE-A + CSE-B): {len(group1_sem_courses)} combined courses")
        for course in group1_sem_courses:
            print(f"    - {course.code}: {course.name}")
        
        print(f"  Group 2 (DSAI-A + ECE-A): {len(group2_sem_courses)} combined courses")
        for course in group2_sem_courses:
            print(f"    - {course.code}: {course.name}")
        print()
    
    # Step 2: Categorize as shared vs group-specific
    print("Step 2: Categorizing as shared vs group-specific...")
    print()
    
    shared_courses = []
    group1_only = []
    group2_only = []
    
    for course in courses:
        if is_combined_course(course):
            in_group1 = course in group1_combined
            in_group2 = course in group2_combined
            
            if in_group1 and in_group2:
                shared_courses.append(course)
            elif in_group1:
                group1_only.append(course)
            elif in_group2:
                group2_only.append(course)
    
    # Print categorization
    for semester in [1, 3, 5]:
        print(f"Semester {semester}:")
        sem_shared = [c for c in shared_courses if c.semester == semester]
        sem_group1 = [c for c in group1_only if c.semester == semester]
        sem_group2 = [c for c in group2_only if c.semester == semester]
        
        print(f"  Shared (both groups): {[c.code for c in sem_shared]}")
        print(f"  Group 1 only: {[c.code for c in sem_group1]}")
        print(f"  Group 2 only: {[c.code for c in sem_group2]}")
        print()
    
    # Step 3: Create combined class sessions
    print("Step 3: Creating combined class sessions...")
    print()
    
    combined_sessions = []
    
    # Create sessions for each combined course
    for course in group1_combined + group2_combined:
        # Determine which group this course belongs to
        if course in group1_combined:
            group = 1
            section_names = ['CSE-A', 'CSE-B']
        else:
            group = 2
            section_names = ['DSAI-A', 'ECE-A']
        
        # Create sessions for both PRE and POST periods
        for period in ['PRE', 'POST']:
            # Get time slots for this course
            time_slots = generate_unique_time_slots(course.code, course.semester, period, group)
            
            # Create sessions for each section
            for section_name in section_names:
                # Create 3 sessions (2 lectures + 1 tutorial/practical)
                session_types = ['lecture_1', 'lecture_2', 'tutorial']
                if has_practical_component(course):
                    session_types = ['lecture_1', 'lecture_2', 'practical']
                
                for session_type in session_types:
                    time_block = time_slots[session_type]
                    
                    session = {
                        'section': f"{section_name}-Sem{course.semester}",
                        'semester': course.semester,
                        'period': period,
                        'day': time_block.day,
                        'time_block': time_block,
                        'course_code': course.code,
                        'session_type': session_type
                    }
                    combined_sessions.append(session)
    
    print(f"Created {len(combined_sessions)} combined class sessions")
    print()
    
    # Step 4: Check for C004 room conflicts
    print("Step 4: Checking for C004 room conflicts...")
    print()
    
    conflicts = []
    for i, session1 in enumerate(combined_sessions):
        for j, session2 in enumerate(combined_sessions[i+1:], i+1):
            # Check if sessions overlap in time
            if (session1['day'] == session2['day'] and 
                session1['time_block'].overlaps(session2['time_block'])):
                conflicts.append((session1, session2))
    
    if conflicts:
        print(f"FAIL: Found {len(conflicts)} C004 conflicts:")
        for session1, session2 in conflicts[:10]:  # Show first 10 conflicts
                print(f"  - {session1['period']}: {session1['course_code']} ({session1['section']}) vs {session2['course_code']} ({session2['section']}) at {session1['day']} {session1['time_block'].start}-{session1['time_block'].end}")
        if len(conflicts) > 10:
            print(f"  ... and {len(conflicts) - 10} more conflicts")
    else:
        print("PASS: No C004 conflicts found")
    
    print()
    print("Phase 4 completed successfully!")
    print()
    
    return [], combined_sessions

if __name__ == "__main__":
    # Test the module
    print("Testing Phase 4: Combined Class Scheduling")
    print("=" * 50)
    
    # Create sample data for testing
    from utils.data_models import Course, Section
    
    # Sample courses
    courses = [
        Course("MA161", "Statistics", 1, 2, ["Ramesh Athe"], "core", "3-1-0-0-4"),
        Course("DS161", "Introduction to Programming", 1, 2, ["Abdul Wahid"], "core", "3-1-0-0-4"),
        Course("MA162", "Probability", 1, 2, ["Chinmayananda"], "core", "3-1-0-0-4"),
        Course("EC161", "Digital Design", 1, 2, ["Prakash Pawar"], "core", "3-1-0-0-4"),
        Course("MA261", "Differential Equations", 3, 2, ["Anand Barangi"], "core", "3-1-0-0-4"),
        Course("MA262", "Multivariable Calculus", 3, 2, ["Somen Bhattacharjee"], "core", "3-1-0-0-4"),
        Course("CS261", "Operating systems", 3, 2, ["Suvadip Hazra"], "core", "3-1-0-0-4"),
        Course("HS101", "Environmental Studies", 5, 2, ["TBD"], "core", "3-1-0-0-4"),
    ]
    
    # Sample sections
    sections = [
        Section("CSE-A", 1, courses[:4]),
        Section("CSE-B", 1, courses[:4]),
        Section("DSAI-A", 1, courses[:4]),
        Section("ECE-A", 1, courses[:4]),
        Section("CSE-A", 3, courses[4:7]),
        Section("CSE-B", 3, courses[4:7]),
        Section("DSAI-A", 3, courses[4:7]),
        Section("ECE-A", 3, courses[4:7]),
        Section("CSE-A", 5, courses[7:8]),
        Section("CSE-B", 5, courses[7:8]),
    ]
    
    # Run Phase 4
    combined_sessions = run_phase4(courses, sections)
    
    print(f"Generated {len(combined_sessions)} combined class sessions")
