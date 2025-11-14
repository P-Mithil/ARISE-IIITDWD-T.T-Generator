"""
Data Generator Module
Generates realistic input data for exam scheduling system:
- Exam data (courses, dates, time slots)
- Student data (roll numbers, courses enrolled)
- Invigilation data (faculty availability)
"""

import pandas as pd
import random
from datetime import datetime, timedelta
from typing import List, Dict
import os

# Base path
BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DATA_PATH = os.path.join(BASE_PATH, "input_data")
# Go up one level from exam schedular to get to root (D:\NO T.T), then DATA/INPUT
ROOT_PATH = os.path.dirname(BASE_PATH)
DATA_INPUT_PATH = os.path.join(ROOT_PATH, "DATA", "INPUT")

def load_course_data() -> pd.DataFrame:
    """Load course data from existing file"""
    course_file = os.path.join(DATA_INPUT_PATH, "course_data.xlsx")
    df = pd.read_excel(course_file)
    # Filter for semesters 1, 3, 5 and departments CSE, DSAI, ECE
    df = df[(df['Semester'].isin([1, 3, 5])) & (df['Department'].isin(['CSE', 'DSAI', 'ECE']))]
    return df

def load_faculty_data() -> pd.DataFrame:
    """Load faculty availability data"""
    faculty_file = os.path.join(DATA_INPUT_PATH, "faculty_availability.xlsx")
    df = pd.read_excel(faculty_file)
    return df

def generate_exam_data() -> pd.DataFrame:
    """Generate exam data for all courses"""
    courses_df = load_course_data()
    
    # Exam dates: Sept 20, 22-26, 29, 2025
    exam_dates = [
        datetime(2025, 9, 20),  # Saturday
        datetime(2025, 9, 22),  # Monday
        datetime(2025, 9, 23),  # Tuesday
        datetime(2025, 9, 24),  # Wednesday
        datetime(2025, 9, 25),  # Thursday
        datetime(2025, 9, 26),  # Friday
        datetime(2025, 9, 29),  # Monday
    ]
    
    time_slots = ['FN', 'AN']  # FN: 10:00-11:30, AN: 15:00-16:30
    
    # Separate core and elective courses
    core_courses = courses_df[courses_df['Elective (Yes/No)'] == 'No'].copy()
    elective_courses = courses_df[courses_df['Elective (Yes/No)'] == 'Yes'].copy()
    
    exam_data = []
    
    # Schedule core courses first (avoid conflicts)
    core_schedule = {}
    student_courses = {}  # Track which courses each student has
    
    # Group core courses by semester
    for sem in [1, 3, 5]:
        sem_core = core_courses[core_courses['Semester'] == sem]
        sem_dates = exam_dates.copy()
        random.shuffle(sem_dates)  # Randomize date assignment
        
        date_idx = 0
        for _, course in sem_core.iterrows():
            # Assign to next available date
            assigned_date = sem_dates[date_idx % len(sem_dates)]
            time_slot = 'FN' if date_idx % 2 == 0 else 'AN'
            
            exam_data.append({
                'Course Code': course['Course Code'],
                'Course Name': course['Course Name'],
                'Semester': int(course['Semester']),
                'Department': course['Department'],
                'Date': assigned_date.strftime('%Y-%m-%d'),
                'Day': assigned_date.strftime('%A'),
                'Time Slot': time_slot,
                'Duration': '1.5 hours',
                'Registered Students': 0,  # Will be calculated from student data
                'Is Elective': False
            })
            
            date_idx += 1
    
    # Schedule elective courses (can share day with 1 core course)
    for sem in [1, 3, 5]:
        sem_elective = elective_courses[elective_courses['Semester'] == sem]
        sem_dates = exam_dates.copy()
        random.shuffle(sem_dates)
        
        date_idx = 0
        for _, course in sem_elective.iterrows():
            assigned_date = sem_dates[date_idx % len(sem_dates)]
            # Alternate between FN and AN
            time_slot = 'AN' if date_idx % 2 == 0 else 'FN'
            
            exam_data.append({
                'Course Code': course['Course Code'],
                'Course Name': course['Course Name'],
                'Semester': int(course['Semester']),
                'Department': course['Department'],
                'Date': assigned_date.strftime('%Y-%m-%d'),
                'Day': assigned_date.strftime('%A'),
                'Time Slot': time_slot,
                'Duration': '1.5 hours',
                'Registered Students': 0,
                'Is Elective': True
            })
            
            date_idx += 1
    
    exam_df = pd.DataFrame(exam_data)
    return exam_df

def generate_student_data() -> pd.DataFrame:
    """Generate student data with proper roll numbers and course enrollments"""
    courses_df = load_course_data()
    
    students = []
    
    # Student counts per semester and branch
    # Sem 1: 320 (CSE-A: 80, CSE-B: 80, DSAI: 80, ECE: 80)
    # Sem 3: 320 (CSE-A: 80, CSE-B: 80, DSAI: 80, ECE: 80)
    # Sem 5: 320 (CSE-A: 80, CSE-B: 80, DSAI: 80, ECE: 80)
    
    # Roll number year mapping
    year_map = {1: 25, 3: 24, 5: 23}
    branch_map = {'CSE': 'CS', 'DSAI': 'DS', 'ECE': 'EC'}
    
    # Generate names
    first_names = ['Aarav', 'Aditya', 'Akash', 'Aman', 'Aniket', 'Arjun', 'Arnav', 'Ayush', 
                   'Dhruv', 'Gaurav', 'Harsh', 'Ishaan', 'Karan', 'Krishna', 'Manish', 'Nikhil',
                   'Pranav', 'Rahul', 'Raj', 'Rohan', 'Sahil', 'Samarth', 'Siddharth', 'Vikram',
                   'Vishal', 'Yash', 'Abhishek', 'Ankit', 'Deepak', 'Gopal', 'Himanshu', 'Jay',
                   'Kunal', 'Mayank', 'Neeraj', 'Piyush', 'Ravi', 'Rishabh', 'Sagar', 'Shubham',
                   'Tarun', 'Utkarsh', 'Varun', 'Vivek', 'Akshay', 'Anmol', 'Chirag', 'Darshan']
    
    last_names = ['Sharma', 'Patel', 'Kumar', 'Singh', 'Gupta', 'Verma', 'Yadav', 'Shah',
                  'Reddy', 'Rao', 'Nair', 'Menon', 'Iyer', 'Joshi', 'Desai', 'Mehta',
                  'Malhotra', 'Kapoor', 'Agarwal', 'Jain', 'Chopra', 'Bansal', 'Goyal', 'Arora',
                  'Saxena', 'Tiwari', 'Mishra', 'Pandey', 'Dubey', 'Dwivedi', 'Trivedi', 'Bhatt']
    
    for semester in [1, 3, 5]:
        year = year_map[semester]
        
        # Get courses for this semester
        sem_courses = courses_df[courses_df['Semester'] == semester]
        core_courses = sem_courses[sem_courses['Elective (Yes/No)'] == 'No']
        elective_courses = sem_courses[sem_courses['Elective (Yes/No)'] == 'Yes']
        
        core_course_codes = core_courses['Course Code'].tolist()
        elective_course_codes = elective_courses['Course Code'].tolist()
        
        # Generate students for each branch and section
        for branch_full in ['CSE', 'DSAI', 'ECE']:
            branch_code = branch_map[branch_full]
            
            # CSE has two sections (A and B), others have one
            sections = ['A', 'B'] if branch_full == 'CSE' else ['A']
            students_per_section = 80 if branch_full == 'CSE' else 80
            
            for section in sections:
                for roll_num in range(1, students_per_section + 1):
                    # Generate roll number: 25BCS100, 24BDS100, etc.
                    roll_number = f"{year}B{branch_code}{100 + roll_num:03d}"
                    
                    # Generate name
                    first_name = random.choice(first_names)
                    last_name = random.choice(last_names)
                    full_name = f"{first_name} {last_name}"
                    
                    # All students have all core courses
                    core_courses_str = ', '.join(core_course_codes)
                    
                    # Each student picks exactly 1 elective
                    elective = random.choice(elective_course_codes) if elective_course_codes else ''
                    
                    students.append({
                        'Roll Number': roll_number,
                        'Name': full_name,
                        'Semester': semester,
                        'Branch': branch_full,
                        'Section': section,
                        'Core Courses': core_courses_str,
                        'Elective Course': elective
                    })
    
    students_df = pd.DataFrame(students)
    return students_df

def generate_invigilation_data() -> pd.DataFrame:
    """Generate invigilation data from faculty availability"""
    faculty_df = load_faculty_data()
    # Return as is, just ensure proper format
    return faculty_df.copy()

def save_all_data():
    """Generate and save all input data files"""
    print("Generating exam data...")
    exam_df = generate_exam_data()
    exam_path = os.path.join(INPUT_DATA_PATH, "exam_data.xlsx")
    exam_df.to_excel(exam_path, index=False)
    print(f"Saved exam data: {len(exam_df)} exams")
    
    print("Generating student data...")
    student_df = generate_student_data()
    student_path = os.path.join(INPUT_DATA_PATH, "student_data.xlsx")
    student_df.to_excel(student_path, index=False)
    print(f"Saved student data: {len(student_df)} students")
    
    print("Generating invigilation data...")
    invigilation_df = generate_invigilation_data()
    invigilation_path = os.path.join(INPUT_DATA_PATH, "invigilation_data.xlsx")
    invigilation_df.to_excel(invigilation_path, index=False)
    print(f"Saved invigilation data: {len(invigilation_df)} faculty members")
    
    # Update registered students count in exam data
    print("Updating registered students count...")
    for _, exam in exam_df.iterrows():
        course_code = exam['Course Code']
        is_elective = exam['Is Elective']
        
        if is_elective:
            # Count students who have this elective
            count = len(student_df[student_df['Elective Course'] == course_code])
        else:
            # Count students in the same semester
            semester = exam['Semester']
            count = len(student_df[student_df['Semester'] == semester])
        
        exam_df.loc[exam_df['Course Code'] == course_code, 'Registered Students'] = count
    
    # Save updated exam data
    exam_df.to_excel(exam_path, index=False)
    print("Updated exam data with student counts")
    
    return exam_df, student_df, invigilation_df

if __name__ == "__main__":
    os.makedirs(INPUT_DATA_PATH, exist_ok=True)
    save_all_data()
    print("\nAll input data files generated successfully!")
