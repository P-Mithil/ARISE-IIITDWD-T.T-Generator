"""
Excel Writer Module
Handles writing seating arrangements and other outputs to Excel files
with proper formatting matching the required layout
"""

import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from typing import List, Dict, Tuple
import os

def create_seating_worksheet(workbook, course_code: str, course_name: str, 
                             room_assignments: List[Dict]) -> None:
    """
    Create a seating arrangement worksheet for a course
    
    Args:
        workbook: openpyxl workbook object
        course_code: Course code (e.g., 'CS161')
        course_name: Course name
        room_assignments: List of dicts, each containing:
            - room_number: str
            - students: List of tuples (student_roll, student_name, course_code)
            - layout: Dict with 'rows' and 'cols' info
    """
    ws = workbook.create_sheet(title=f"{course_code}")
    
    # Title
    ws.merge_cells('A1:F1')
    title_cell = ws['A1']
    title_cell.value = f"{course_code} - {course_name}"
    title_cell.font = Font(size=16, bold=True)
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    
    row = 3
    
    for room_assignment in room_assignments:
        room_number = room_assignment['room_number']
        students = room_assignment['students']
        layout = room_assignment.get('layout', {'rows': 6, 'cols': 4})
        
        # Room header
        ws.merge_cells(f'A{row}:F{row}')
        room_cell = ws[f'A{row}']
        room_cell.value = f"Room {room_number}"
        room_cell.font = Font(size=14, bold=True)
        room_cell.alignment = Alignment(horizontal='center', vertical='center')
        room_cell.fill = PatternFill(start_color='D3D3D3', end_color='D3D3D3', fill_type='solid')
        row += 2
        
        # Create seating grid
        # Layout: BOARD at top, WINDOW left, DOOR right
        # 4 columns (COL1, COL2, COL3, COL4), 6 rows
        # Each cell has 2 students (left and right side of bench)
        
        # Header row with BOARD label
        ws.merge_cells(f'B{row}:E{row}')
        board_cell = ws[f'B{row}']
        board_cell.value = 'BOARD'
        board_cell.font = Font(size=12, bold=True)
        board_cell.alignment = Alignment(horizontal='center', vertical='center')
        row += 1
        
        # Column headers
        col_headers = ['WINDOW', 'COL1', 'COL2', 'COL3', 'COL4', 'DOOR']
        for col_idx, header in enumerate(col_headers, start=1):
            cell = ws.cell(row=row, column=col_idx)
            if header in ['WINDOW', 'DOOR']:
                cell.value = header
                cell.font = Font(size=10, bold=True)
                cell.alignment = Alignment(horizontal='center', vertical='center', text_rotation=90)
            else:
                cell.value = header
                cell.font = Font(size=10, bold=True)
                cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.fill = PatternFill(start_color='E6E6FA', end_color='E6E6FA', fill_type='solid')
        
        row += 1
        
        # Seating grid: 6 rows, 4 columns (COL1-COL4)
        # Each cell contains 2 students (left and right side of bench)
        num_rows = layout['rows']
        num_cols = layout['cols']
        
        student_idx = 0
        for seat_row in range(num_rows):
            # WINDOW label (first column)
            window_cell = ws.cell(row=row, column=1)
            if seat_row == num_rows // 2:  # Middle row
                window_cell.value = 'WINDOW'
                window_cell.font = Font(size=10, bold=True)
                window_cell.alignment = Alignment(horizontal='center', vertical='center', text_rotation=90)
            
            # Data columns (COL1-COL4)
            for col_idx in range(1, num_cols + 1):
                excel_col = col_idx + 1  # +1 because column 1 is WINDOW
                cell = ws.cell(row=row, column=excel_col)
                
                # Each cell has 2 students (left and right side of bench)
                # Students are stored as (roll, name, course_code) tuples
                cell_parts = []
                
                if student_idx < len(students):
                    student1 = students[student_idx]
                    student_idx += 1
                    # Format: Roll number on first line, name on second
                    cell_parts.append(f"{student1[0]}\n{student1[1]}")
                    
                    if student_idx < len(students):
                        student2 = students[student_idx]
                        student_idx += 1
                        cell_parts.append(f"{student2[0]}\n{student2[1]}")
                
                if cell_parts:
                    # Join with separator line (use simple dashes for Excel compatibility)
                    if len(cell_parts) == 2:
                        cell.value = cell_parts[0] + "\n" + "-" * 20 + "\n" + cell_parts[1]
                    else:
                        cell.value = cell_parts[0]
                else:
                    cell.value = ""
                
                # Formatting
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                cell.font = Font(size=8)
                cell.border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                # Set row height to accommodate 2 students
                ws.row_dimensions[row].height = 60
            
            # DOOR label (last column)
            door_cell = ws.cell(row=row, column=6)
            if seat_row == num_rows // 2:  # Middle row
                door_cell.value = 'DOOR'
                door_cell.font = Font(size=10, bold=True)
                door_cell.alignment = Alignment(horizontal='center', vertical='center', text_rotation=90)
            
            row += 1
        
        # Add spacing between rooms
        row += 2
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 12  # WINDOW column
    for col in ['B', 'C', 'D', 'E']:  # COL1-COL4
        ws.column_dimensions[col].width = 20
    ws.column_dimensions['F'].width = 12  # DOOR column
    
    # Adjust row heights
    for row_num in range(1, row):
        ws.row_dimensions[row_num].height = 30

def create_invigilation_list_worksheet(workbook, invigilation_data: List[Dict]) -> None:
    """Create invigilation list worksheet"""
    ws = workbook.create_sheet(title="Invigilation List")
    
    # Headers
    headers = ['Date', 'Day', 'Time Slot', 'Room Number', 'Course Code', 'Course Name', 
               'Faculty 1', 'Faculty 2']
    
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.value = header
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        cell.font = Font(bold=True, color='FFFFFF')
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Data rows
    for row_idx, data in enumerate(invigilation_data, start=2):
        ws.cell(row=row_idx, column=1).value = data.get('Date', '')
        ws.cell(row=row_idx, column=2).value = data.get('Day', '')
        ws.cell(row=row_idx, column=3).value = data.get('Time Slot', '')
        ws.cell(row=row_idx, column=4).value = data.get('Room Number', '')
        ws.cell(row=row_idx, column=5).value = data.get('Course Code', '')
        ws.cell(row=row_idx, column=6).value = data.get('Course Name', '')
        ws.cell(row=row_idx, column=7).value = data.get('Faculty 1', '')
        ws.cell(row=row_idx, column=8).value = data.get('Faculty 2', '')
    
    # Adjust column widths
    column_widths = [12, 10, 12, 15, 12, 30, 20, 20]
    for col_idx, width in enumerate(column_widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

def create_exam_schedule_worksheet(workbook, schedule_data: List[Dict]) -> None:
    """Create exam schedule worksheet"""
    ws = workbook.create_sheet(title="Exam Schedule")
    
    # Headers
    headers = ['Date', 'Day', 'Time Slot', 'Course Code', 'Course Name', 
               'Semester', 'Department', 'Number of Students', 'Assigned Rooms']
    
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.value = header
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        cell.font = Font(bold=True, color='FFFFFF')
        cell.alignment = Alignment(horizontal='center', vertical='center')
    
    # Data rows
    for row_idx, data in enumerate(schedule_data, start=2):
        ws.cell(row=row_idx, column=1).value = data.get('Date', '')
        ws.cell(row=row_idx, column=2).value = data.get('Day', '')
        ws.cell(row=row_idx, column=3).value = data.get('Time Slot', '')
        ws.cell(row=row_idx, column=4).value = data.get('Course Code', '')
        ws.cell(row=row_idx, column=5).value = data.get('Course Name', '')
        ws.cell(row=row_idx, column=6).value = data.get('Semester', '')
        ws.cell(row=row_idx, column=7).value = data.get('Department', '')
        ws.cell(row=row_idx, column=8).value = data.get('Number of Students', '')
        ws.cell(row=row_idx, column=9).value = data.get('Assigned Rooms', '')
    
    # Adjust column widths
    column_widths = [12, 10, 12, 12, 35, 10, 12, 18, 20]
    for col_idx, width in enumerate(column_widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width
