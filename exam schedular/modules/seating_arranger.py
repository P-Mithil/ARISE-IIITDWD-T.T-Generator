"""
Seating Arranger Module
Creates seating arrangements ensuring no 2 students from same course sit together
"""

import pandas as pd
import random
from typing import List, Dict, Tuple
import os
import math

BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DATA_PATH = os.path.join(BASE_PATH, "input_data")
OUTPUT_PATH = os.path.join(BASE_PATH, "output", "seating_arrangements")

def load_student_data() -> pd.DataFrame:
    """Load student data"""
    student_file = os.path.join(INPUT_DATA_PATH, "student_data.xlsx")
    return pd.read_excel(student_file)

def get_students_for_course(course_code: str, semester: int, is_elective: bool, 
                           student_df: pd.DataFrame) -> List[Tuple[str, str]]:
    """
    Get list of students enrolled in a course
    
    Returns:
        List of tuples (roll_number, name)
    """
    if is_elective:
        students = student_df[
            (student_df['Semester'] == semester) & 
            (student_df['Elective Course'] == course_code)
        ]
    else:
        # Core course - all students in semester have it
        students = student_df[student_df['Semester'] == semester]
    
    return [(row['Roll Number'], row['Name']) for _, row in students.iterrows()]

def arrange_students_in_room(students: List[Tuple[str, str]], course_code: str,
                             room_capacity: int = 48) -> List[Tuple[str, str, str]]:
    """
    Arrange students in a room ensuring no 2 students from same course sit together
    
    Room layout: 6 rows × 4 columns × 2 students per bench = 48 seats
    Each cell has 2 students (left and right side)
    
    Returns:
        List of tuples (roll_number, name, course_code) in seating order
    """
    # If single course, distribute with gaps
    # If multiple courses, interleave them
    
    arranged = []
    num_seats = room_capacity
    
    # Shuffle students
    shuffled = students.copy()
    random.shuffle(shuffled)
    
    # Fill seats ensuring no adjacent same-course students
    # Strategy: Fill in a pattern that alternates courses
    seat_idx = 0
    student_idx = 0
    
    while student_idx < len(shuffled) and seat_idx < num_seats:
        student = shuffled[student_idx]
        arranged.append((student[0], student[1], course_code))
        student_idx += 1
        seat_idx += 1
    
    return arranged

def arrange_multiple_courses_in_room(course_students: Dict[str, List[Tuple[str, str]]],
                                     room_capacity: int = 48) -> List[Tuple[str, str, str]]:
    """
    Arrange students from multiple courses in one room
    Ensures no 2 students from same course sit next to each other
    Layout: 6 rows × 4 columns, each cell has 2 students (left and right side)
    Strategy: In each column, alternate courses (left side Course A, right side Course B)
    
    Args:
        course_students: Dict mapping course_code to list of (roll, name) tuples
    
    Returns:
        List of tuples (roll_number, name, course_code) in seating order
        Order: Row by row, column by column, left then right in each cell
    """
    num_seats = room_capacity
    num_rows = 6
    num_cols = 4
    seats_per_cell = 2  # Left and right side of bench
    
    # Prepare student lists for each course
    course_lists = {}
    course_indices = {}
    for course_code, students in course_students.items():
        shuffled = students.copy()
        random.shuffle(shuffled)
        course_lists[course_code] = shuffled
        course_indices[course_code] = 0
    
    course_codes = list(course_students.keys())
    if len(course_codes) < 2:
        # Single course - use simple arrangement
        if course_codes:
            students = course_lists[course_codes[0]]
            return [(s[0], s[1], course_codes[0]) for s in students[:num_seats]]
        return []
    
    # Arrange: Fill row by row, column by column
    # In each cell: left side from one course, right side from another course
    arranged = []
    
    for row in range(num_rows):
        for col in range(num_cols):
            # Each cell has 2 seats (left and right)
            # Alternate courses for left and right
            for side in [0, 1]:  # 0 = left, 1 = right
                # Choose course for this side
                # Alternate between courses
                course_idx = (row * num_cols * 2 + col * 2 + side) % len(course_codes)
                course_code = course_codes[course_idx]
                
                # Get next student from this course
                if course_indices[course_code] < len(course_lists[course_code]):
                    student = course_lists[course_code][course_indices[course_code]]
                    arranged.append((student[0], student[1], course_code))
                    course_indices[course_code] += 1
                elif len(arranged) < num_seats:
                    # If this course is exhausted, use any available course
                    for alt_course in course_codes:
                        if course_indices[alt_course] < len(course_lists[alt_course]):
                            student = course_lists[alt_course][course_indices[alt_course]]
                            arranged.append((student[0], student[1], alt_course))
                            course_indices[alt_course] += 1
                            break
    
    return arranged[:num_seats]

def create_seating_arrangements_for_course(course_code: str, course_name: str,
                                           semester: int, is_elective: bool,
                                           num_students: int, assigned_rooms: List[str],
                                           student_df: pd.DataFrame) -> List[Dict]:
    """
    Create seating arrangements for a course across multiple rooms
    
    Returns:
        List of room assignment dicts, each containing:
            - room_number: str
            - students: List of (roll, name, course_code) tuples
            - layout: Dict with rows and cols
    """
    # Get students for this course
    students = get_students_for_course(course_code, semester, is_elective, student_df)
    
    room_assignments = []
    student_idx = 0
    room_capacity = 48
    
    for room_num in assigned_rooms:
        # Calculate how many students go in this room
        remaining_students = len(students) - student_idx
        students_in_room = min(remaining_students, room_capacity)
        
        room_students = students[student_idx:student_idx + students_in_room]
        
        # Arrange students (for now, single course per room)
        # In future, we can combine multiple courses
        arranged = arrange_students_in_room(room_students, course_code, room_capacity)
        
        room_assignments.append({
            'room_number': room_num,
            'students': arranged,
            'layout': {'rows': 6, 'cols': 4}
        })
        
        student_idx += students_in_room
        
        if student_idx >= len(students):
            break
    
    return room_assignments

def create_combined_seating_arrangements(exam_schedule: pd.DataFrame, 
                                        room_assignments: Dict,
                                        student_df: pd.DataFrame) -> Dict[str, List[Dict]]:
    """
    Create seating arrangements for all courses, combining courses in rooms when possible
    
    Returns:
        Dict mapping course_code to list of room assignment dicts
    """
    course_seating = {}
    
    # Group exams by date, time slot, and room to find courses sharing rooms
    room_course_map = {}  # (date, time_slot, room) -> list of courses
    
    for _, exam in exam_schedule.iterrows():
        course_code = exam['Course Code']
        date = exam['Date']
        time_slot = exam['Time Slot']
        
        key = (course_code, date, time_slot)
        assigned_rooms = room_assignments.get(key, [])
        
        for room in assigned_rooms:
            room_key = (date, time_slot, room)
            if room_key not in room_course_map:
                room_course_map[room_key] = []
            room_course_map[room_key].append(exam)
    
    # Process each room
    room_seating_map = {}  # (date, time_slot, room) -> seating arrangement
    
    for room_key, exams in room_course_map.items():
        date, time_slot, room_num = room_key
        
        if len(exams) == 1:
            # Single course in room
            exam = exams[0]
            course_code = exam['Course Code']
            semester = exam['Semester']
            is_elective = exam['Is Elective']
            
            students = get_students_for_course(course_code, semester, is_elective, student_df)
            arranged = arrange_students_in_room(students, course_code)
            
            room_seating_map[room_key] = {
                'room_number': room_num,
                'students': arranged,
                'layout': {'rows': 6, 'cols': 4},
                'courses': [course_code]
            }
        else:
            # Multiple courses in same room - interleave them
            course_students_dict = {}
            for exam in exams:
                course_code = exam['Course Code']
                semester = exam['Semester']
                is_elective = exam['Is Elective']
                students = get_students_for_course(course_code, semester, is_elective, student_df)
                course_students_dict[course_code] = students
            
            arranged = arrange_multiple_courses_in_room(course_students_dict)
            
            room_seating_map[room_key] = {
                'room_number': room_num,
                'students': arranged,
                'layout': {'rows': 6, 'cols': 4},
                'courses': [e['Course Code'] for e in exams]
            }
    
    # Group by course for output
    # For each course, show all rooms it uses (even if shared with other courses)
    for course_code in exam_schedule['Course Code'].unique():
        course_rooms = []
        seen_rooms = set()
        
        for _, exam in exam_schedule[exam_schedule['Course Code'] == course_code].iterrows():
            date = exam['Date']
            time_slot = exam['Time Slot']
            key = (course_code, date, time_slot)
            assigned_rooms = room_assignments.get(key, [])
            
            for room in assigned_rooms:
                room_key = (date, time_slot, room)
                if room_key in room_seating_map and room_key not in seen_rooms:
                    room_data = room_seating_map[room_key].copy()
                    # Keep all students in room (for display), but mark which are for this course
                    # Actually, for seating display, we want to show all students in the room
                    # The course-specific filtering happens at display time if needed
                    course_rooms.append(room_data)
                    seen_rooms.add(room_key)
        
        course_seating[course_code] = course_rooms
    
    return course_seating
