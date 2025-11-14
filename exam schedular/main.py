"""
Main Script for Exam Scheduling System
Orchestrates all modules to generate:
1. Input data files
2. Invigilation list
3. Exam schedule
4. Seating arrangements
"""

import os
import sys
import pandas as pd
from openpyxl import Workbook

# Add modules to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.data_generator import save_all_data
from modules.exam_scheduler import optimize_exam_schedule, assign_rooms_to_exams
from modules.invigilation_assigner import assign_invigilators
from modules.seating_arranger import create_combined_seating_arrangements, load_student_data
from modules.excel_writer import create_seating_worksheet, create_invigilation_list_worksheet, create_exam_schedule_worksheet
from modules.exam_timetable_generator import create_exam_timetable

BASE_PATH = os.path.dirname(os.path.abspath(__file__))
INPUT_DATA_PATH = os.path.join(BASE_PATH, "input_data")
OUTPUT_PATH = os.path.join(BASE_PATH, "output")
SEATING_OUTPUT_PATH = os.path.join(OUTPUT_PATH, "seating_arrangements")

def main():
    print("=" * 60)
    print("EXAM SCHEDULING SYSTEM")
    print("=" * 60)
    
    # Step 1: Generate input data
    print("\n[Step 1] Generating input data files...")
    try:
        exam_df, student_df, invigilation_df = save_all_data()
        print("[OK] Input data generated successfully")
    except Exception as e:
        print(f"[ERROR] Error generating input data: {e}")
        return
    
    # Step 2: Optimize exam schedule
    print("\n[Step 2] Optimizing exam schedule...")
    try:
        schedule_df = optimize_exam_schedule()
        print(f"[OK] Exam schedule created: {len(schedule_df)} exams")
    except Exception as e:
        print(f"[ERROR] Error creating exam schedule: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 3: Assign rooms to exams
    print("\n[Step 3] Assigning rooms to exams...")
    try:
        room_assignments = assign_rooms_to_exams(schedule_df)
        print(f"[OK] Rooms assigned to {len(room_assignments)} exam sessions")
    except Exception as e:
        print(f"[ERROR] Error assigning rooms: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 4: Assign invigilators
    print("\n[Step 4] Assigning invigilators...")
    try:
        schedule_list = schedule_df.to_dict('records')
        invigilation_list = assign_invigilators(schedule_list, room_assignments)
        print(f"[OK] Invigilators assigned to {len(invigilation_list)} rooms")
    except Exception as e:
        print(f"[ERROR] Error assigning invigilators: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 5: Create seating arrangements
    print("\n[Step 5] Creating seating arrangements...")
    try:
        student_df = load_student_data()
        course_seating = create_combined_seating_arrangements(
            schedule_df, room_assignments, student_df
        )
        print(f"[OK] Seating arrangements created for {len(course_seating)} courses")
    except Exception as e:
        print(f"[ERROR] Error creating seating arrangements: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 6: Generate comprehensive exam timetable (all in one file)
    print("\n[Step 6] Generating comprehensive exam timetable...")
    try:
        timetable_path = create_exam_timetable(
            schedule_df, invigilation_list, course_seating, room_assignments
        )
        print(f"[OK] Comprehensive exam timetable created with all sheets")
    except Exception as e:
        print(f"[ERROR] Error creating exam timetable: {e}")
        import traceback
        traceback.print_exc()
    
    # Step 7: Also generate separate files (optional)
    print("\n[Step 7] Generating separate output files...")
    
    # 7.1: Invigilation list
    try:
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet
        create_invigilation_list_worksheet(wb, invigilation_list)
        invigilation_path = os.path.join(OUTPUT_PATH, "invigilation_list.xlsx")
        wb.save(invigilation_path)
        print(f"[OK] Invigilation list saved: {invigilation_path}")
    except Exception as e:
        print(f"[ERROR] Error saving invigilation list: {e}")
    
    # 7.2: Exam schedule
    try:
        schedule_list = schedule_df.to_dict('records')
        # Add assigned rooms to schedule
        for item in schedule_list:
            key = (item['Course Code'], item['Date'], item['Time Slot'])
            rooms = room_assignments.get(key, [])
            item['Assigned Rooms'] = ', '.join(rooms) if rooms else 'TBD'
            item['Number of Students'] = item.get('Registered Students', 0)
        
        wb = Workbook()
        wb.remove(wb.active)
        create_exam_schedule_worksheet(wb, schedule_list)
        schedule_path = os.path.join(OUTPUT_PATH, "exam_schedule.xlsx")
        wb.save(schedule_path)
        print(f"[OK] Exam schedule saved: {schedule_path}")
    except Exception as e:
        print(f"[ERROR] Error saving exam schedule: {e}")
    
    # 7.3: Seating arrangements (one file per course)
    try:
        os.makedirs(SEATING_OUTPUT_PATH, exist_ok=True)
        
        # Get course names from exam schedule
        course_info = {}
        for _, exam in schedule_df.iterrows():
            course_code = exam['Course Code']
            if course_code not in course_info:
                course_info[course_code] = exam['Course Name']
        
        seating_count = 0
        for course_code, room_assignments_list in course_seating.items():
            if not room_assignments_list:
                continue
            
            wb = Workbook()
            wb.remove(wb.active)
            
            course_name = course_info.get(course_code, course_code)
            create_seating_worksheet(wb, course_code, course_name, room_assignments_list)
            
            seating_path = os.path.join(SEATING_OUTPUT_PATH, f"{course_code}_seating.xlsx")
            wb.save(seating_path)
            seating_count += 1
        
        print(f"[OK] Seating arrangements saved: {seating_count} files in {SEATING_OUTPUT_PATH}")
    except Exception as e:
        print(f"[ERROR] Error saving seating arrangements: {e}")
    
    print("\n" + "=" * 60)
    print("EXAM SCHEDULING SYSTEM - COMPLETE")
    print("=" * 60)
    print(f"\nMain output file:")
    print(f"  - exam_timetable.xlsx (ALL IN ONE - Schedule, Invigilation, Seating)")
    print(f"\nSeparate output files saved in: {OUTPUT_PATH}")
    print(f"  - invigilation_list.xlsx")
    print(f"  - exam_schedule.xlsx")
    print(f"  - seating_arrangements/ (seating files)")

if __name__ == "__main__":
    main()
