"""
Exam Timetable Generator
Creates a comprehensive exam timetable Excel file with all exam information
"""

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from typing import List, Dict
from datetime import datetime
import os

BASE_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DATA_PATH = os.path.join(BASE_PATH, "input_data")
OUTPUT_PATH = os.path.join(BASE_PATH, "output")

def create_exam_timetable(exam_schedule: pd.DataFrame, invigilation_list: List[Dict], 
                         course_seating: Dict, room_assignments: Dict) -> None:
    """
    Create a comprehensive exam timetable Excel file with multiple sheets:
    1. Exam Schedule (main timetable view)
    2. Invigilation List
    3. Seating Arrangements (one sheet per course)
    """
    wb = Workbook()
    wb.remove(wb.active)  # Remove default sheet
    
    # Colors
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    fn_fill = PatternFill(start_color='FFE699', end_color='FFE699', fill_type='solid')  # Yellow for FN
    an_fill = PatternFill(start_color='D5E8D4', end_color='D5E8D4', fill_type='solid')  # Light green for AN
    header_font = Font(bold=True, color='FFFFFF', size=12)
    course_font = Font(size=10)
    time_font = Font(bold=True, size=10)
    
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Sheet 1: Exam Schedule (Timetable View)
    ws_schedule = wb.create_sheet(title="Exam Schedule")
    
    # Get unique dates and sort them
    dates = sorted(exam_schedule['Date'].unique())
    days = [datetime.strptime(d, '%Y-%m-%d').strftime('%A') for d in dates]
    
    # Header row
    ws_schedule['A1'] = 'Time Slot'
    ws_schedule['A1'].font = header_font
    ws_schedule['A1'].fill = header_fill
    ws_schedule['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws_schedule['A1'].border = thin_border
    
    # Date headers
    for col_idx, (date, day) in enumerate(zip(dates, days), start=2):
        col_letter = get_column_letter(col_idx)
        cell = ws_schedule[f'{col_letter}1']
        cell.value = f"{day}\n{date}"
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = thin_border
    
    # Time slots
    time_slots = ['FN', 'AN']
    time_labels = ['FN: 10:00 AM to 11:30 AM', 'AN: 03:00 PM to 04:30 PM']
    
    row = 2
    for time_slot, time_label in zip(time_slots, time_labels):
        # Time slot label
        cell = ws_schedule[f'A{row}']
        cell.value = time_label
        cell.font = time_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border
        cell.fill = fn_fill if time_slot == 'FN' else an_fill
        
        # Fill in courses for each date
        for col_idx, date in enumerate(dates, start=2):
            col_letter = get_column_letter(col_idx)
            
            # Get exams for this date and time slot
            exams = exam_schedule[
                (exam_schedule['Date'] == date) & 
                (exam_schedule['Time Slot'] == time_slot)
            ]
            
            if not exams.empty:
                # Combine all courses for this slot
                course_info = []
                for _, exam in exams.iterrows():
                    course_code = exam['Course Code']
                    course_name = exam['Course Name']
                    rooms = room_assignments.get((course_code, date, time_slot), [])
                    rooms_str = ', '.join(rooms) if rooms else 'TBD'
                    course_info.append(f"{course_code}\n{course_name}\nRooms: {rooms_str}")
                
                cell = ws_schedule[f'{col_letter}{row}']
                cell.value = '\n\n'.join(course_info)
                cell.font = course_font
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                cell.border = thin_border
                cell.fill = fn_fill if time_slot == 'FN' else an_fill
            else:
                cell = ws_schedule[f'{col_letter}{row}']
                cell.value = '----'
                cell.alignment = Alignment(horizontal='center', vertical='center')
                cell.border = thin_border
                cell.fill = fn_fill if time_slot == 'FN' else an_fill
        
        row += 1
    
    # Adjust column widths
    ws_schedule.column_dimensions['A'].width = 25
    for col_idx in range(2, len(dates) + 2):
        ws_schedule.column_dimensions[get_column_letter(col_idx)].width = 30
    
    # Sheet 2: Invigilation List
    ws_invigilation = wb.create_sheet(title="Invigilation List")
    
    headers = ['Date', 'Day', 'Time Slot', 'Room Number', 'Course Code', 'Course Name', 
               'Faculty 1', 'Faculty 2']
    
    for col_idx, header in enumerate(headers, start=1):
        cell = ws_invigilation.cell(row=1, column=col_idx)
        cell.value = header
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border
    
    for row_idx, invig in enumerate(invigilation_list, start=2):
        ws_invigilation.cell(row=row_idx, column=1).value = invig.get('Date', '')
        ws_invigilation.cell(row=row_idx, column=2).value = invig.get('Day', '')
        ws_invigilation.cell(row=row_idx, column=3).value = invig.get('Time Slot', '')
        ws_invigilation.cell(row=row_idx, column=4).value = invig.get('Room Number', '')
        ws_invigilation.cell(row=row_idx, column=5).value = invig.get('Course Code', '')
        ws_invigilation.cell(row=row_idx, column=6).value = invig.get('Course Name', '')
        ws_invigilation.cell(row=row_idx, column=7).value = invig.get('Faculty 1', '')
        ws_invigilation.cell(row=row_idx, column=8).value = invig.get('Faculty 2', '')
        
        for col_idx in range(1, 9):
            cell = ws_invigilation.cell(row=row_idx, column=col_idx)
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Adjust column widths
    column_widths = [12, 10, 12, 15, 12, 30, 20, 20]
    for col_idx, width in enumerate(column_widths, start=1):
        ws_invigilation.column_dimensions[get_column_letter(col_idx)].width = width
    
    # Sheet 3+: Seating Arrangements (one sheet per course)
    from modules.excel_writer import create_seating_worksheet
    
    # Get course names from exam schedule
    course_info = {}
    for _, exam in exam_schedule.iterrows():
        course_code = exam['Course Code']
        if course_code not in course_info:
            course_info[course_code] = exam['Course Name']
    
    for course_code, room_assignments_list in course_seating.items():
        if not room_assignments_list:
            continue
        
        course_name = course_info.get(course_code, course_code)
        create_seating_worksheet(wb, course_code, course_name, room_assignments_list)
    
    # Save the workbook
    output_path = os.path.join(OUTPUT_PATH, "exam_timetable.xlsx")
    wb.save(output_path)
    print(f"[OK] Comprehensive exam timetable saved: {output_path}")
    
    return output_path


