"""
Invigilation Assigner Module
Assigns faculty members to exam rooms based on availability
"""

import pandas as pd
import random
from typing import List, Dict
from datetime import datetime
import os

BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DATA_PATH = os.path.join(BASE_PATH, "input_data")

def load_faculty_data() -> pd.DataFrame:
    """Load faculty availability data"""
    faculty_file = os.path.join(INPUT_DATA_PATH, "invigilation_data.xlsx")
    return pd.read_excel(faculty_file)

def is_faculty_available(faculty_name: str, date: str, time_slot: str, 
                        faculty_df: pd.DataFrame) -> bool:
    """Check if faculty is available for given date and time slot"""
    faculty_row = faculty_df[faculty_df['Faculty Name'] == faculty_name]
    if faculty_row.empty:
        return False
    
    # Parse date to get day of week
    exam_date = datetime.strptime(date, '%Y-%m-%d')
    day_name = exam_date.strftime('%A')
    
    available_days = str(faculty_row.iloc[0]['Available Days'])
    unavailable_slots = str(faculty_row.iloc[0]['Unavailable Time Slots'])
    
    # Check if day is available
    if day_name not in available_days:
        return False
    
    # Check if time slot is unavailable
    # Convert time slot to check format
    time_check = '10 AM' if time_slot == 'FN' else '3 PM'
    if time_check in unavailable_slots or time_slot in unavailable_slots:
        return False
    
    return True

def assign_invigilators(exam_schedule: List[Dict], room_assignments: Dict) -> List[Dict]:
    """
    Assign invigilators to each exam room
    
    Args:
        exam_schedule: List of exam schedule entries
        room_assignments: Dict mapping (course_code, date, time_slot) to list of rooms
    
    Returns:
        List of invigilation assignments
    """
    faculty_df = load_faculty_data()
    faculty_list = faculty_df['Faculty Name'].tolist()
    
    invigilation_list = []
    faculty_usage = {}  # Track faculty assignments per date/time
    
    for exam in exam_schedule:
        course_code = exam['Course Code']
        course_name = exam['Course Name']
        date = exam['Date']
        time_slot = exam['Time Slot']
        day = exam['Day']
        
        # Get rooms assigned to this exam
        key = (course_code, date, time_slot)
        rooms = room_assignments.get(key, [])
        
        for room in rooms:
            # Assign 2 faculty per room
            available_faculty = [
                f for f in faculty_list 
                if is_faculty_available(f, date, time_slot, faculty_df)
            ]
            
            # Remove faculty already assigned to this date/time
            date_time_key = f"{date}_{time_slot}"
            if date_time_key not in faculty_usage:
                faculty_usage[date_time_key] = []
            
            available_faculty = [f for f in available_faculty 
                               if f not in faculty_usage[date_time_key]]
            
            # If not enough available, use any faculty
            if len(available_faculty) < 2:
                available_faculty = [f for f in faculty_list 
                                    if f not in faculty_usage[date_time_key]]
            
            # Randomly select 2 faculty
            if len(available_faculty) >= 2:
                selected = random.sample(available_faculty, 2)
            elif len(available_faculty) == 1:
                selected = [available_faculty[0], random.choice(faculty_list)]
            else:
                selected = random.sample(faculty_list, 2)
            
            faculty1, faculty2 = selected[0], selected[1]
            
            # Track usage
            faculty_usage[date_time_key].extend(selected)
            
            invigilation_list.append({
                'Date': date,
                'Day': day,
                'Time Slot': time_slot,
                'Room Number': room,
                'Course Code': course_code,
                'Course Name': course_name,
                'Faculty 1': faculty1,
                'Faculty 2': faculty2
            })
    
    return invigilation_list
