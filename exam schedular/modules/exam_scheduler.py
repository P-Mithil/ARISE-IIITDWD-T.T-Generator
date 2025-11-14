"""
Exam Scheduler Module
Schedules exams across dates and time slots, avoiding conflicts
"""

import pandas as pd
import random
from typing import List, Dict, Set
from datetime import datetime
import os
import math

BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DATA_PATH = os.path.join(BASE_PATH, "input_data")
OUTPUT_PATH = os.path.join(BASE_PATH, "output")

def load_exam_data() -> pd.DataFrame:
    """Load exam data"""
    exam_file = os.path.join(INPUT_DATA_PATH, "exam_data.xlsx")
    return pd.read_excel(exam_file)

def load_student_data() -> pd.DataFrame:
    """Load student data"""
    student_file = os.path.join(INPUT_DATA_PATH, "student_data.xlsx")
    return pd.read_excel(student_file)

def optimize_exam_schedule() -> pd.DataFrame:
    """
    Optimize exam schedule to avoid conflicts
    - No student should have 2 core courses on same day
    - Try to avoid 1 core + 1 elective on same day
    """
    exam_df = load_exam_data()
    student_df = load_student_data()
    
    # Group exams by semester
    schedule_data = []
    
    for semester in [1, 3, 5]:
        sem_exams = exam_df[exam_df['Semester'] == semester].copy()
        sem_students = student_df[student_df['Semester'] == semester]
        
        # Separate core and elective
        core_exams = sem_exams[sem_exams['Is Elective'] == False].copy()
        elective_exams = sem_exams[sem_exams['Is Elective'] == True].copy()
        
        # Get unique dates and time slots
        exam_dates = [
            '2025-09-20',  # Saturday
            '2025-09-22',  # Monday
            '2025-09-23',  # Tuesday
            '2025-09-24',  # Wednesday
            '2025-09-25',  # Thursday
            '2025-09-26',  # Friday
            '2025-09-29',  # Monday
        ]
        
        time_slots = ['FN', 'AN']
        
        # Schedule core exams first (distribute across dates)
        core_scheduled = []
        date_slot_idx = 0
        
        for _, exam in core_exams.iterrows():
            date_idx = date_slot_idx // 2
            slot_idx = date_slot_idx % 2
            
            if date_idx < len(exam_dates):
                exam_date = exam_dates[date_idx]
                time_slot = time_slots[slot_idx]
                
                exam['Date'] = exam_date
                exam['Day'] = datetime.strptime(exam_date, '%Y-%m-%d').strftime('%A')
                exam['Time Slot'] = time_slot
                
                core_scheduled.append(exam)
                date_slot_idx += 1
        
        # Schedule elective exams (can share day with 1 core)
        elective_scheduled = []
        date_slot_idx = 0
        
        for _, exam in elective_exams.iterrows():
            date_idx = date_slot_idx // 2
            slot_idx = date_slot_idx % 2
            
            if date_idx < len(exam_dates):
                exam_date = exam_dates[date_idx]
                # Alternate time slot (opposite of core if possible)
                time_slot = time_slots[(slot_idx + 1) % 2]
                
                exam['Date'] = exam_date
                exam['Day'] = datetime.strptime(exam_date, '%Y-%m-%d').strftime('%A')
                exam['Time Slot'] = time_slot
                
                elective_scheduled.append(exam)
                date_slot_idx += 1
        
        schedule_data.extend(core_scheduled)
        schedule_data.extend(elective_scheduled)
    
    schedule_df = pd.DataFrame(schedule_data)
    
    # Calculate number of students for each exam
    for _, exam in schedule_df.iterrows():
        course_code = exam['Course Code']
        is_elective = exam['Is Elective']
        semester = exam['Semester']
        
        if is_elective:
            # Count students who have this elective
            count = len(student_df[
                (student_df['Semester'] == semester) & 
                (student_df['Elective Course'] == course_code)
            ])
        else:
            # All students in semester have core courses
            count = len(student_df[student_df['Semester'] == semester])
        
        schedule_df.loc[schedule_df['Course Code'] == course_code, 'Registered Students'] = count
    
    return schedule_df

def assign_rooms_to_exams(schedule_df: pd.DataFrame) -> Dict:
    """
    Assign rooms to exams based on number of students
    Room capacity: 48 students (6 rows × 4 columns × 2 per bench)
    
    Returns:
        Dict mapping (course_code, date, time_slot) to list of room numbers
    """
    # Generate room numbers (C101, C102, ..., C150, etc.)
    room_numbers = []
    for prefix in ['C']:
        for num in range(101, 201):  # C101 to C200
            room_numbers.append(f"{prefix}{num}")
    
    room_assignments = {}
    room_usage = {}  # Track which rooms are used at which date/time
    
    for _, exam in schedule_df.iterrows():
        course_code = exam['Course Code']
        date = exam['Date']
        time_slot = exam['Time Slot']
        num_students = exam['Registered Students']
        
        # Calculate number of rooms needed
        rooms_needed = math.ceil(num_students / 48)
        
        key = (course_code, date, time_slot)
        date_time_key = f"{date}_{time_slot}"
        
        # Get available rooms (not used at this date/time)
        if date_time_key not in room_usage:
            room_usage[date_time_key] = []
        
        available_rooms = [r for r in room_numbers if r not in room_usage[date_time_key]]
        
        # Assign rooms
        assigned_rooms = []
        for _ in range(rooms_needed):
            if available_rooms:
                room = available_rooms.pop(0)
                assigned_rooms.append(room)
                room_usage[date_time_key].append(room)
            else:
                # If no more available, reuse a room (multiple courses can share)
                room = random.choice(room_numbers)
                assigned_rooms.append(room)
        
        room_assignments[key] = assigned_rooms
    
    return room_assignments
