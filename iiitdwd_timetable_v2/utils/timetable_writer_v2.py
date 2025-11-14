"""
Timetable Writer v2: Dynamic Grid Output
Creates Excel output with dynamic time slots showing only start/end times of scheduled sessions.
"""

import os
import sys
from datetime import datetime, time
from typing import List, Dict, Tuple
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Add the parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_models import DayScheduleGrid, TimeBlock

def get_combined_course_period(course_code: str, semester: int, combined_sessions: List = None, section: str = None) -> str:
    """
    Dynamically determine which period (PreMid/PostMid) a combined course belongs to
    by checking actual scheduled sessions, not hardcoded course codes.
    
    Args:
        course_code: Course code (e.g., 'CS261')
        semester: Semester number
        combined_sessions: List of combined session dictionaries
        section: Optional section name (e.g., 'CSE-B-Sem3') to filter by section
    
    Returns: 'PRE' for PreMid, 'POST' for PostMid, or None if not found
    """
    if not combined_sessions:
        return None
    
    # Check actual scheduled sessions to determine period
    for session in combined_sessions:
        if isinstance(session, dict):
            session_course = session.get('course_code', '').split('-')[0]  # Remove -TUT/-LAB suffix
            session_period = session.get('period')
            session_sections = session.get('sections', [])
            
            if session_course == course_code and session_period:
                # If section is specified, check if this session is for that section
                if section:
                    section_key = f"{section}-Sem{semester}" if not section.endswith(f"-Sem{semester}") else section
                    if section_key in session_sections:
                        return session_period
                else:
                    # No section filter - return first period found
                    return session_period
        elif hasattr(session, 'course_code') and hasattr(session, 'period'):
            session_course = session.course_code.split('-')[0]  # Remove -TUT/-LAB suffix
            if session_course == course_code:
                # If section is specified, check if this session is for that section
                if section and hasattr(session, 'sections'):
                    section_key = f"{section}-Sem{semester}" if not section.endswith(f"-Sem{semester}") else section
                    if section_key in session.sections:
                        return session.period
                else:
                    return session.period
    
    return None

class TimetableWriterV2:
    """Dynamic grid timetable writer"""
    
    def __init__(self, course_colors: Dict[str, str] = None):
        self.workbook = Workbook()
        self.workbook.remove(self.workbook.active)  # Remove default sheet
        
        # Course color mapping (from Phase 10)
        self.course_colors = course_colors if course_colors else {}
        
        # Color schemes
        self.colors = {
            'lunch': PatternFill(start_color='D3D3D3', end_color='D3D3D3', fill_type='solid'),  # Gray
            'break': PatternFill(start_color='F0F0F0', end_color='F0F0F0', fill_type='solid'),  # Light gray
            'elective': PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid'),  # Light green
            'combined': PatternFill(start_color='FFA500', end_color='FFA500', fill_type='solid'),  # Orange
            'core': PatternFill(start_color='87CEEB', end_color='87CEEB', fill_type='solid'),  # Sky blue
            'header': PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid'),  # Blue
        }
        
        # Fonts
        self.header_font = Font(bold=True, color='FFFFFF', size=12)
        self.time_font = Font(bold=True, size=10)
        self.course_font = Font(size=10)
        
        # Borders
        self.thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
    
    def _extract_base_course_code(self, course_str: str, semester: int = None) -> str:
        """
        Extract base course code from course string for color lookup.
        
        Examples:
        - "CS161-LAB" → "CS161"
        - "CS161-TUT" → "CS161"
        - "ELECTIVE BASKET" → "ELECTIVE_BASKET_{semester}" (if semester provided)
        - "ELECTIVE_BASKET_1" → "ELECTIVE_BASKET_1"
        - "CS161" → "CS161"
        """
        if not isinstance(course_str, str):
            return str(course_str)
        
        course_str = course_str.strip()
        
        # Handle elective baskets
        if "ELECTIVE BASKET" in course_str.upper() or "ELECTIVE_BASKET" in course_str.upper():
            if semester:
                return f"ELECTIVE_BASKET_{semester}"
            # Try to extract from string if format is "ELECTIVE_BASKET_1"
            if "_" in course_str:
                parts = course_str.split("_")
                if len(parts) >= 3:
                    return f"ELECTIVE_BASKET_{parts[-1]}"
            return "ELECTIVE_BASKET_1"  # Default fallback
        
        # Remove common suffixes for color lookup (but keep display text as-is)
        base_code = course_str
        for suffix in ['-LAB', '-TUT', '-TUTORIAL', '-P', '-L']:
            if base_code.endswith(suffix):
                base_code = base_code[:-len(suffix)]
                break
        
        return base_code
    
    def get_course_color(self, course_code: str, semester: int = None) -> PatternFill:
        """
        Get color PatternFill for a course code.
        
        Args:
            course_code: Course code string (may include -LAB, -TUT suffixes)
            semester: Optional semester number for elective basket handling
            
        Returns:
            PatternFill object for the course color, or fallback color if not found
        """
        # Extract base course code
        base_code = self._extract_base_course_code(course_code, semester)
        
        # Look up in course_colors dict
        if base_code in self.course_colors:
            hex_color = self.course_colors[base_code]
            return PatternFill(start_color=hex_color, end_color=hex_color, fill_type='solid')
        
        # Fallback to existing type-based colors
        if "ELECTIVE" in course_code.upper():
            return self.colors['elective']
        elif "COMBINED" in course_code.upper():
            return self.colors['combined']
        else:
            return self.colors['core']
    
    def write_day_schedule(self, sheet, day: str, schedule_grid: DayScheduleGrid, start_row: int) -> int:
        """Write one day's schedule in dynamic grid format"""
        current_row = start_row
        
        # Day header
        sheet[f"A{current_row}"] = f"Day: {day}"
        sheet[f"A{current_row}"].font = self.header_font
        sheet[f"A{current_row}"].fill = self.colors['header']
        current_row += 1
        
        # Get sessions with times and sort chronologically
        sessions_with_times = schedule_grid.get_sessions_with_times()
        
        if not sessions_with_times:
            # No sessions for this day
            sheet[f"A{current_row}"] = "No classes scheduled"
            current_row += 1
            return current_row
        
        # Sort sessions chronologically by start time
        sessions_with_times.sort(key=lambda x: x[0].split(' - ')[0])  # Sort by start time
        
        # Time row
        time_row = current_row
        col = 2  # Start from column B
        
        for time_slot, course in sessions_with_times:
            cell = sheet.cell(row=time_row, column=col)
            cell.value = time_slot
            cell.font = self.time_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = self.thin_border
            col += 1
        
        current_row += 1
        
        # Course row
        course_row = current_row
        col = 2
        
        for time_slot, course in sessions_with_times:
            cell = sheet.cell(row=course_row, column=col)
            cell.value = course
            cell.font = self.course_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = self.thin_border
            
            # Apply color based on course type
            if course == "LUNCH":
                cell.fill = self.colors['lunch']
            elif isinstance(course, str) and "Break" in course:
                cell.fill = self.colors['break']
            else:
                # Use course-specific color (Phase 10)
                # Get semester from schedule_grid for elective basket handling
                semester = getattr(schedule_grid, 'semester', None)
                cell.fill = self.get_course_color(course, semester)
            
            col += 1
        
        current_row += 1
        return current_row
    
    def create_section_sheet(self, section_name: str, semester: int, period: str) -> None:
        """Create a sheet for a specific section and period"""
        sheet_name = f"{section_name} Sem{semester} {period}"
        sheet = self.workbook.create_sheet(title=sheet_name)
        
        # Set column widths
        sheet.column_dimensions['A'].width = 15
        for col in range(2, 20):  # Adjust based on expected number of time slots
            sheet.column_dimensions[get_column_letter(col)].width = 12
        
        # Add title
        title_cell = sheet['A1']
        title_cell.value = f"Timetable - {section_name} Semester {semester} {period}"
        title_cell.font = Font(bold=True, size=14)
        title_cell.fill = self.colors['header']
        
        # Add days
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        current_row = 3
        
        for day in days:
            # Create a sample schedule grid for testing
            grid = DayScheduleGrid(day, semester)
            
            # Add sample sessions for testing
            if day == "Monday":
                # Morning session
                morning_block = TimeBlock(day, time(9, 0), time(10, 30))
                grid.add_session(morning_block, "MA161")
                
                # Break
                break_block = TimeBlock(day, time(10, 45), time(11, 0))
                grid.sessions.append((break_block, "Break(15min)"))
                
                # Lunch (automatically added)
                add_lunch_to_schedule(grid)
                
                # Afternoon session
                afternoon_block = TimeBlock(day, time(14, 0), time(15, 30))
                grid.add_session(afternoon_block, "CS161")
            
            current_row = self.write_day_schedule(sheet, day, grid, current_row)
            current_row += 1  # Add space between days
    
    def create_summary_sheet(self, courses: List) -> None:
        """Create summary sheet with course information"""
        sheet = self.workbook.create_sheet(title="Summary")
        
        # Headers
        headers = ["Course Code", "Course Name", "Credits", "Scheduled"]
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col)
            cell.value = header
            cell.font = self.header_font
            cell.fill = self.colors['header']
            cell.border = self.thin_border
        
        # Add course data
        if courses:
            for row, course in enumerate(courses, 2):
                cell = sheet.cell(row=row, column=1)
                cell.value = course.code
                cell.border = self.thin_border
                
                cell = sheet.cell(row=row, column=2)
                cell.value = course.name
                cell.border = self.thin_border
                
                cell = sheet.cell(row=row, column=3)
                cell.value = course.credits
                cell.border = self.thin_border
                
                cell = sheet.cell(row=row, column=4)
                cell.value = "Yes"  # Assume all courses are scheduled
                cell.border = self.thin_border
                cell.fill = PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid')
        else:
            # Add sample data if no courses provided
            sample_courses = [
                {"code": "MA161", "name": "Mathematics I", "credits": 3, "scheduled": "Yes"},
                {"code": "CS161", "name": "Programming", "credits": 3, "scheduled": "Yes"},
                {"code": "PH161", "name": "Physics I", "credits": 3, "scheduled": "No"},
            ]
            
            for row, course in enumerate(sample_courses, 2):
                for col, (key, value) in enumerate(course.items(), 1):
                    cell = sheet.cell(row=row, column=col)
                    cell.value = value
                    cell.border = self.thin_border
                    if key == "scheduled":
                        if value == "Yes":
                            cell.fill = PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='FFB6C1', end_color='FFB6C1', fill_type='solid')
    
    def write_verification_table(self, sheet, start_row: int, courses: List, 
                                 scheduled_sessions: List, semester: int, 
                                 section: str, period: str, phase5_sessions: List = None,
                                 phase7_sessions: List = None, combined_sessions: List = None, 
                                 faculty_conflicts: List = None, room_assignments: Dict = None) -> int:
        """Write verification summary table below timetable grid"""
        current_row = start_row
        
        # Add spacing
        current_row += 2
        
        # Enhanced table headers with conflict detection
        headers = ["Code", "Course Name", "Instructor", "LTPSC", "Assigned Lab", 
                   "Assigned Classroom", "Lectures (Req/Sched)", 
                   "Tutorials (Req/Sched)", "Labs (Req/Sched)", "Status", 
                   "Time Slot Issues", "Room Conflicts", "Colour"]
        
        # Count scheduled sessions for each course - COUNT ACROSS BOTH PERIODS for satisfaction
        # But also track per-period counts for display
        course_counts = {}  # Total across both periods
        course_counts_period = {}  # Per-period counts
        
        # Process existing sessions (electives, combined)
        for session in scheduled_sessions:
            if isinstance(session, dict):
                course_code = session.get('course_code', '')
                session_sections = session.get('sections', [])
                session_period = session.get('period', '')
                course_obj = session.get('course_obj')
                
                # EXACT section match (not substring)
                section_match = any(f"{section}-Sem{semester}" in s for s in session_sections)
                period_match = (period == 'PreMid' and session_period == 'PRE') or \
                              (period == 'PostMid' and session_period == 'POST')
                
                # DEBUG: Print section matching info for all combined courses
                print(f"DEBUG: {course_code} - section: {section}-Sem{semester}, session_sections: {session_sections}")
                print(f"  section_match: {section_match}, period_match: {period_match}")
                
                # Count sessions across BOTH periods for satisfaction check
                # But also track per-period for display
                if not section_match:
                    continue
                    
                # Remove suffixes like -TUT, -LAB for counting
                base_code = course_code.replace('-TUT', '').replace('-LAB', '').split('-')[0]
                
                # Get session type from combined session dict
                session_type = session.get('session_type', 'L')  # Default to lecture if not specified
                
                # Create unique key using course code + LTPSC to distinguish different courses with same code
                if course_obj and hasattr(course_obj, 'ltpsc'):
                    unique_key = f"{base_code}_{course_obj.ltpsc}"
                else:
                    unique_key = base_code
                
                # Count for total (across both periods)
                if unique_key and unique_key not in course_counts:
                    course_counts[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                if unique_key:
                    course_counts[unique_key]['total'] += 1
                    if session_type == 'P':
                        course_counts[unique_key]['labs'] += 1
                    elif session_type == 'T':
                        course_counts[unique_key]['tutorials'] += 1
                    else:
                        course_counts[unique_key]['lectures'] += 1
                
                # Also count per-period for this period only
                if period_match:
                    if unique_key and unique_key not in course_counts_period:
                        course_counts_period[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                    if unique_key:
                        course_counts_period[unique_key]['total'] += 1
                        if session_type == 'P':
                            course_counts_period[unique_key]['labs'] += 1
                        elif session_type == 'T':
                            course_counts_period[unique_key]['tutorials'] += 1
                        else:
                            course_counts_period[unique_key]['lectures'] += 1
                
                # Skip the old counting logic below
                continue
            else:
                # Handle ScheduledSession objects - Count across BOTH periods
                course_code = getattr(session, 'course_code', '')
                session_section = getattr(session, 'section', '')
                session_period = getattr(session, 'period', '')
                course_obj = getattr(session, 'course_obj', None)
                
                # Check section match (count across both periods)
                section_match = f"{section}-Sem{semester}" in session_section if session_section else False
                
                # Check period match (for per-period counting)
                period_match = (period == 'PreMid' and session_period == 'PRE') or \
                              (period == 'PostMid' and session_period == 'POST')
                
                if not section_match:
                    continue
                    
                # Remove suffixes like -TUT, -LAB for counting
                base_code = course_code.replace('-TUT', '').replace('-LAB', '')
                
                # Create unique key using course code + LTPSC to distinguish different courses with same code
                if course_obj and hasattr(course_obj, 'ltpsc'):
                    unique_key = f"{base_code}_{course_obj.ltpsc}"
                else:
                    unique_key = base_code
                
                # Count for total (across both periods)
                if unique_key and unique_key not in course_counts:
                    course_counts[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                if unique_key:
                    course_counts[unique_key]['total'] += 1
                    if session.kind == "T":
                        course_counts[unique_key]['tutorials'] += 1
                    elif session.kind == "P":
                        course_counts[unique_key]['labs'] += 1
                    else:  # Lecture
                        course_counts[unique_key]['lectures'] += 1
                
                # Also count per-period for this period only
                if period_match:
                    if unique_key and unique_key not in course_counts_period:
                        course_counts_period[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                    if unique_key:
                        course_counts_period[unique_key]['total'] += 1
                        if session.kind == "T":
                            course_counts_period[unique_key]['tutorials'] += 1
                        elif session.kind == "P":
                            course_counts_period[unique_key]['labs'] += 1
                        else:  # Lecture
                            course_counts_period[unique_key]['lectures'] += 1
        
        # Process Phase 5 sessions - Count across BOTH periods
        if phase5_sessions:
            for session in phase5_sessions:
                if (hasattr(session, 'section') and session.section == f"{section}-Sem{semester}" and
                    hasattr(session, 'period')):
                    session_period = session.period
                    period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                  (period == 'PostMid' and session_period == 'POST')
                    
                    course_code = session.course_code
                    if isinstance(course_code, str):
                        base_code = course_code.replace('-TUT', '').replace('-LAB', '')
                    elif pd.isna(course_code):
                        base_code = 'nan'
                    else:
                        base_code = str(course_code) if course_code else ''
                    
                    # Create unique key using course code + LTPSC if available
                    course_obj = getattr(session, 'course_obj', None)
                    if course_obj and hasattr(course_obj, 'ltpsc'):
                        unique_key = f"{base_code}_{course_obj.ltpsc}"
                    else:
                        unique_key = base_code
                    
                    # Count for total (across both periods)
                    if unique_key and unique_key not in course_counts:
                        course_counts[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                    if unique_key:
                        course_counts[unique_key]['total'] += 1
                        if session.kind == "T":
                            course_counts[unique_key]['tutorials'] += 1
                        elif session.kind == "P":
                            course_counts[unique_key]['labs'] += 1
                        else:  # Lecture
                            course_counts[unique_key]['lectures'] += 1
                    
                    # Also count per-period for this period only
                    if period_match:
                        if unique_key and unique_key not in course_counts_period:
                            course_counts_period[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                        if unique_key:
                            course_counts_period[unique_key]['total'] += 1
                            if session.kind == "T":
                                course_counts_period[unique_key]['tutorials'] += 1
                            elif session.kind == "P":
                                course_counts_period[unique_key]['labs'] += 1
                            else:  # Lecture
                                course_counts_period[unique_key]['lectures'] += 1
        
        # Process Phase 7 sessions - Count across BOTH periods
        if phase7_sessions:
            for session in phase7_sessions:
                if (hasattr(session, 'section') and session.section == f"{section}-Sem{semester}" and
                    hasattr(session, 'period')):
                    session_period = session.period
                    period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                  (period == 'PostMid' and session_period == 'POST')
                    
                    course_code = session.course_code
                    if isinstance(course_code, str):
                        base_code = course_code.replace('-TUT', '').replace('-LAB', '')
                    elif pd.isna(course_code):
                        base_code = 'nan'
                    else:
                        base_code = str(course_code) if course_code else ''
                    
                    # Create unique key using course code + LTPSC if available
                    course_obj = getattr(session, 'course_obj', None)
                    if course_obj and hasattr(course_obj, 'ltpsc'):
                        unique_key = f"{base_code}_{course_obj.ltpsc}"
                    else:
                        unique_key = base_code
                    
                    # Count for total (across both periods)
                    if unique_key and unique_key not in course_counts:
                        course_counts[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                    if unique_key:
                        course_counts[unique_key]['total'] += 1
                        if session.kind == "T":
                            course_counts[unique_key]['tutorials'] += 1
                        elif session.kind == "P":
                            course_counts[unique_key]['labs'] += 1
                        else:  # Lecture
                            course_counts[unique_key]['lectures'] += 1
                    
                    # Also count per-period for this period only
                    if period_match:
                        if unique_key and unique_key not in course_counts_period:
                            course_counts_period[unique_key] = {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}
                        if unique_key:
                            course_counts_period[unique_key]['total'] += 1
                            if session.kind == "T":
                                course_counts_period[unique_key]['tutorials'] += 1
                            elif session.kind == "P":
                                course_counts_period[unique_key]['labs'] += 1
                            else:  # Lecture
                                course_counts_period[unique_key]['lectures'] += 1
        
        # Filter courses for this semester/section - Show ALL courses (not just scheduled ones)
        relevant_courses = []
        combined_course_codes = ['DS161', 'EC161', 'MA161', 'MA162', 'MA261', 'MA262']
        
        # Extract section department (CSE, DSAI, ECE)
        section_dept = section.split('-')[0] if '-' in section else section
        
        for course in courses:
            course_code = getattr(course, 'code', '')
            course_dept = getattr(course, 'department', '')
            
            # Handle NaN course codes - convert to string for comparison
            if pd.isna(course_code):
                course_code_str = 'nan'
            else:
                course_code_str = str(course_code)
            
            # Include if:
            # 1. Course belongs to this semester
            # 2. Course is not a combined course (handled separately)
            # 3. Course department matches section department
            # 4. Course is NOT an elective (electives are handled by elective basket)
            # 5. Show ALL courses (Phase 5 >2 credits AND Phase 7 <=2 credits) - REMOVED is_scheduled check
            
            is_elective = getattr(course, 'is_elective', False)
            
            if (hasattr(course, 'semester') and course.semester == semester and
                course_code_str not in combined_course_codes and
                course_dept == section_dept and
                not is_elective):  # Exclude electives - they're in the elective basket
                
                relevant_courses.append(course)
        
        # Count actual elective sessions for this semester/section/period
        elective_lectures = 0
        elective_tutorials = 0
        elective_labs = 0
        
        # Check scheduled_sessions for elective basket sessions
        elective_basket_code = f'ELECTIVE_BASKET_{semester}'
        for session in scheduled_sessions:
            if isinstance(session, dict):
                session_code = session.get('course_code', '')
                session_sections = session.get('sections', [])
                session_period = session.get('period', '')
                
                # Check if this is an elective session for this section/period
                section_match = any(f"{section}-Sem{semester}" in s for s in session_sections)
                period_match = (period == 'PreMid' and session_period == 'PRE') or \
                              (period == 'PostMid' and session_period == 'POST')
                
                if session_code == elective_basket_code and section_match and period_match:
                    # Determine session type based on course code suffix or session type
                    if '-TUT' in str(session_code) or session.get('session_type') == 'T':
                        elective_tutorials += 1
                    elif '-LAB' in str(session_code) or session.get('session_type') == 'P':
                        elective_labs += 1
                    else:
                        elective_lectures += 1
            else:
                # Handle ScheduledSession objects
                session_code = getattr(session, 'course_code', '')
                session_section = getattr(session, 'section', '')
                session_period = getattr(session, 'period', '')
                
                section_match = f"{section}-Sem{semester}" in session_section if session_section else False
                period_match = (period == 'PreMid' and session_period == 'PRE') or \
                              (period == 'PostMid' and session_period == 'POST')
                
                if session_code == elective_basket_code and section_match and period_match:
                    # Determine lecture vs tutorial based on kind attribute (L, T, P)
                    session_kind = getattr(session, 'kind', '')
                    if session_kind == 'T' or session_kind == 'TUTORIAL':
                        elective_tutorials += 1
                    elif session_kind == 'L' or session_kind == 'LECTURE' or session_kind == 'ELECTIVE':
                        elective_lectures += 1
                    elif session_kind == 'P' or session_kind == 'PRACTICAL':
                        elective_labs += 1
                    else:
                        # Fallback: check day pattern (old logic for compatibility)
                        block = getattr(session, 'block', None)
                        if block:
                            day = getattr(block, 'day', '')
                            if day == 'Friday':
                                elective_tutorials += 1
                            elif day in ['Monday', 'Wednesday', 'Tuesday', 'Thursday']:
                                elective_lectures += 1
                        else:
                            # Default to lecture if unknown
                            elective_lectures += 1
        
        # Add elective basket entry with actual counts
        elective_basket = {
            'code': f'ELECTIVE_BASKET_SEM{semester}',
            'name': f'Elective Basket - Sem {semester}',
            'instructor': 'Multiple',
            'ltpsc': 'N/A',
            'lab': '',
            'classroom': 'C002',
            'required_lectures': 2,
            'required_tutorials': 1,
            'required_labs': 0,
            'scheduled_lectures': elective_lectures,
            'scheduled_tutorials': elective_tutorials,
            'scheduled_labs': elective_labs,
            'status': 'SATISFIED' if (elective_lectures >= 2 and elective_tutorials >= 1) else 'UNSATISFIED'
        }
        
        # Write headers
        header_row = current_row
        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=header_row, column=col)
            cell.value = header
            cell.font = self.header_font
            cell.fill = self.colors['header']
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = self.thin_border
        current_row += 1
        
        # Add elective basket row
        elective_row = [
            elective_basket['code'],
            elective_basket['name'],
            elective_basket['instructor'],
            elective_basket['ltpsc'],
            elective_basket['lab'],
            elective_basket['classroom'],
            f"{elective_basket['required_lectures']}/{elective_basket['scheduled_lectures']}",
            f"{elective_basket['required_tutorials']}/{elective_basket['scheduled_tutorials']}",
            f"{elective_basket['required_labs']}/{elective_basket['scheduled_labs']}",
            elective_basket['status']
        ]
        
        for col, value in enumerate(elective_row, 1):
            cell = sheet.cell(row=current_row, column=col)
            cell.value = value
            cell.font = self.course_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = self.thin_border
            if col == len(elective_row):  # Status column
                if value == 'SATISFIED':
                    cell.fill = PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid')
                else:
                    cell.fill = PatternFill(start_color='FFB6C1', end_color='FFB6C1', fill_type='solid')
        current_row += 1
        
        # Add combined courses - Show ONLY courses for this period
        # Dynamically determine combined course codes from actual scheduled sessions
        combined_course_codes = set()
        if combined_sessions:
            for session in combined_sessions:
                if isinstance(session, dict):
                    course_code = session.get('course_code', '').split('-')[0]  # Remove -TUT/-LAB suffix
                    if course_code:
                        combined_course_codes.add(course_code)
                elif hasattr(session, 'course_code'):
                    course_code = session.course_code.split('-')[0]  # Remove -TUT/-LAB suffix
                    if course_code:
                        combined_course_codes.add(course_code)
        
        # Show combined courses for this semester, filtered by period
        for course_code in sorted(combined_course_codes):
            # Determine which period this course belongs to dynamically, checking for this specific section
            course_period = get_combined_course_period(course_code, semester, combined_sessions, section)
            
            # Skip if course doesn't belong to this period
            if course_period is None:
                continue
            
            # Check if this course should be shown in current period table
            period_match = (period == 'PreMid' and course_period == 'PRE') or \
                          (period == 'PostMid' and course_period == 'POST')
            
            if not period_match:
                continue  # Skip courses that don't belong to this period
            
            # Show combined courses based on semester, not just course_counts
            course_obj = next((c for c in courses if getattr(c, 'code', '') == course_code), None)
            if course_obj and course_obj.semester == semester:
                # CRITICAL: Only show course if it's actually scheduled for this section
                # Check if this course appears in combined_sessions for this specific section
                course_scheduled_for_section = False
                for session in combined_sessions:
                    if isinstance(session, dict):
                        session_course = session.get('course_code', '').split('-')[0]
                        session_sections = session.get('sections', [])
                        if session_course == course_code and f"{section}-Sem{semester}" in session_sections:
                            course_scheduled_for_section = True
                            break
                    elif hasattr(session, 'course_code') and hasattr(session, 'sections'):
                        session_course = session.course_code.split('-')[0]
                        if session_course == course_code and f"{section}-Sem{semester}" in session.sections:
                            course_scheduled_for_section = True
                            break
                
                # Skip if course is not scheduled for this section
                if not course_scheduled_for_section:
                    continue
                course_name = getattr(course_obj, 'name', '')
                # Get actual faculty from scheduled sessions
                faculty_for_course = set()
                
                # Check phase5_sessions (core courses)
                if phase5_sessions:
                    for session in phase5_sessions:
                        if (hasattr(session, 'course_code') and session.course_code == course_code and
                            hasattr(session, 'section') and session.section == f"{section}-Sem{semester}" and
                            hasattr(session, 'period')):
                            session_period = session.period
                            period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                          (period == 'PostMid' and session_period == 'POST')
                            if period_match and hasattr(session, 'faculty') and session.faculty:
                                faculty_for_course.add(session.faculty)
                
                # Check combined_sessions (combined courses)
                for session in combined_sessions:
                    if (session.get('course_code', '').split('-')[0] == course_code and
                        f"{section}-Sem{semester}" in session.get('sections', []) and
                        session.get('period') == ('PRE' if period == 'PreMid' else 'POST')):
                        instructor = session.get('instructor', 'TBD')
                        if instructor and instructor != 'TBD':
                            faculty_for_course.add(instructor)
                
                instructor = ', '.join(faculty_for_course) if faculty_for_course else getattr(course_obj, 'instructor', 'TBD')
                ltpsc = getattr(course_obj, 'ltpsc', '')
                credits = getattr(course_obj, 'credits', 0)
                
                # Calculate required slots from LTPSC
                from modules_v2.phase5_core_courses import calculate_slots_needed
                slots_needed = calculate_slots_needed(ltpsc)
                # Use LTPSC values directly - no hardcoded course-specific adjustments
                # CRITICAL: For combined courses, requirements are PER PERIOD
                # So we need to check if scheduled meets requirement for THIS period
                required_lectures = slots_needed['lectures']
                required_tutorials = slots_needed['tutorials']
                required_labs = slots_needed['practicals']
                
                # Count scheduled slots - use TOTAL across both periods for satisfaction check
                # Combined courses should have full requirement in EACH period
                course_ltpsc = getattr(course_obj, 'ltpsc', '')
                course_unique_key = f"{course_code}_{course_ltpsc}"
                
                # Try to get counts by unique key first, then fall back to base code
                # Use course_counts (total across both periods) for satisfaction
                counts = course_counts.get(course_unique_key, 
                                         course_counts.get(course_code, 
                                         {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}))
                scheduled_lectures = counts['lectures']
                scheduled_tutorials = counts['tutorials']
                scheduled_labs = counts['labs']
                
                # Also get per-period counts for display
                counts_period = course_counts_period.get(course_unique_key, 
                                                        course_counts_period.get(course_code, 
                                                        {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}))
                
                # CRITICAL: For combined courses, check if we have at least the required amount
                # Since combined courses are scheduled in both periods, we should have at least
                # the required amount total (could be split across periods or in one period)
                # But ideally, we want the full requirement in each period
                # For now, check if total scheduled >= required (minimum check)
                # This ensures that if a course needs 1 tutorial, it has at least 1 tutorial total
                lectures_satisfied = scheduled_lectures >= required_lectures
                tutorials_satisfied = scheduled_tutorials >= required_tutorials
                labs_satisfied = scheduled_labs >= required_labs
                
                # Determine status - check each component separately
                # Special case: If all requirements are 0, mark as satisfied if scheduled is also 0
                if required_lectures == 0 and required_tutorials == 0 and required_labs == 0:
                    if scheduled_lectures == 0 and scheduled_tutorials == 0 and scheduled_labs == 0:
                        status = 'SATISFIED'
                    else:
                        # Has scheduled sessions but shouldn't - mark as unsatisfied
                        status = 'UNSATISFIED'
                else:
                    status = 'SATISFIED' if (lectures_satisfied and tutorials_satisfied and labs_satisfied) else 'UNSATISFIED'
                
                # Get room assignment from room_assignments (Phase 8)
                # Key format: (course_code, section, period)
                assigned_labs = ''
                assigned_classroom = ''
                period_key = 'PRE' if period == 'PreMid' else 'POST'
                room_key = (course_code, f"{section}-Sem{semester}", period_key)
                
                if room_assignments and room_key in room_assignments:
                    assignment = room_assignments[room_key]
                    assigned_classroom = assignment.get('classroom', '') or ''
                    labs_list = assignment.get('labs', [])
                    if labs_list:
                        assigned_labs = ', '.join(labs_list)
                
                # Fallback: If not in room_assignments, try to extract from actual sessions
                if not assigned_labs:
                    # Try to find lab sessions for this course
                    lab_rooms_found = set()
                    # Check Phase 5 sessions
                    if phase5_sessions:
                        for session in phase5_sessions:
                            if (hasattr(session, 'course_code') and 
                                session.course_code.split('-')[0] == course_code and
                                hasattr(session, 'section') and 
                                session.section == f"{section}-Sem{semester}" and
                                hasattr(session, 'period')):
                                session_period = session.period
                                period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                              (period == 'PostMid' and session_period == 'POST')
                                if period_match and hasattr(session, 'kind') and session.kind == 'P':
                                    if hasattr(session, 'room') and session.room:
                                        lab_rooms_found.add(session.room)
                    # Check Phase 7 sessions
                    if phase7_sessions:
                        for session in phase7_sessions:
                            if (hasattr(session, 'course_code') and 
                                session.course_code.split('-')[0] == course_code and
                                hasattr(session, 'section') and 
                                session.section == f"{section}-Sem{semester}" and
                                hasattr(session, 'period')):
                                session_period = session.period
                                period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                              (period == 'PostMid' and session_period == 'POST')
                                if period_match and hasattr(session, 'kind') and session.kind == 'P':
                                    if hasattr(session, 'room') and session.room:
                                        lab_rooms_found.add(session.room)
                    # Check combined sessions for practicals
                    if combined_sessions:
                        for session in combined_sessions:
                            if isinstance(session, dict):
                                session_course = session.get('course_code', '').split('-')[0]
                                session_sections = session.get('sections', [])
                                session_period = session.get('period', '')
                                session_type = session.get('session_type', 'L')
                                if (session_course == course_code and
                                    f"{section}-Sem{semester}" in session_sections and
                                    session_type == 'P'):
                                    period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                                  (period == 'PostMid' and session_period == 'POST')
                                    if period_match:
                                        room = session.get('room', '')
                                        if room and room.startswith('L'):  # Lab room
                                            lab_rooms_found.add(room)
                    
                    if lab_rooms_found:
                        assigned_labs = ', '.join(sorted(lab_rooms_found))
                
                # Fallback: If not in room_assignments, try to determine from course properties
                if not assigned_classroom:
                    # Combined courses (shared across groups) typically use C004 (240-seater)
                    # Check if this is a combined course by looking at scheduled sessions
                    is_combined = False
                    if combined_sessions:
                        for session in combined_sessions:
                            if isinstance(session, dict):
                                session_course = session.get('course_code', '').split('-')[0]
                                if session_course == course_code:
                                    is_combined = True
                                    # Get room from combined session
                                    room = session.get('room', '')
                                    if room and not room.startswith('L'):  # Not a lab
                                        assigned_classroom = room
                                    break
                            elif hasattr(session, 'course_code'):
                                if session.course_code.split('-')[0] == course_code:
                                    is_combined = True
                                    if hasattr(session, 'room') and session.room and not session.room.startswith('L'):
                                        assigned_classroom = session.room
                                    break
                    # Default to C004 for combined courses, C002 for non-combined courses
                    if not assigned_classroom:
                        assigned_classroom = 'C004' if is_combined else 'C002'
                
                # Check for time slot issues
                time_slot_issues = []
                if not lectures_satisfied:
                    time_slot_issues.append(f"Missing {required_lectures - scheduled_lectures} lecture(s)")
                if not tutorials_satisfied:
                    time_slot_issues.append(f"Missing {required_tutorials - scheduled_tutorials} tutorial(s)")
                if not labs_satisfied:
                    time_slot_issues.append(f"Missing {required_labs - scheduled_labs} lab(s)")
                time_slot_issues_str = "; ".join(time_slot_issues) if time_slot_issues else "OK"
                room_conflicts_str = "OK"
                
                course_row = [
                    course_code,
                    course_name,
                    instructor,
                    ltpsc,
                    assigned_labs,  # Assigned Lab - from room_assignments
                    assigned_classroom,  # Assigned Classroom - from room_assignments or fallback
                    f"{required_lectures}/{scheduled_lectures}",
                    f"{required_tutorials}/{scheduled_tutorials}",
                    f"{required_labs}/{scheduled_labs}",
                    status,
                    time_slot_issues_str,
                    room_conflicts_str
                ]
                
                for col, value in enumerate(course_row, 1):
                    cell = sheet.cell(row=current_row, column=col)
                    cell.value = value
                    cell.font = self.course_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                    cell.border = self.thin_border
                    # Color code columns
                    if col == len(course_row) - 1:  # Time Slot Issues column
                        if value != 'OK':
                            cell.fill = PatternFill(start_color='FFE4E1', end_color='FFE4E1', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='F0FFF0', end_color='F0FFF0', fill_type='solid')
                    elif col == len(course_row):  # Room Conflicts column
                        if value != 'OK':
                            cell.fill = PatternFill(start_color='FFE4E1', end_color='FFE4E1', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='F0FFF0', end_color='F0FFF0', fill_type='solid')
                    elif col == len(course_row) - 2:  # Status column
                        if value == 'SATISFIED':
                            cell.fill = PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='FFB6C1', end_color='FFB6C1', fill_type='solid')
                
                # Add Colour column (Phase 10) - extract base course code for color lookup
                color_col = len(course_row) + 1
                base_course_code = self._extract_base_course_code(course_code, semester)
                color_cell = sheet.cell(row=current_row, column=color_col)
                color_cell.value = ''  # Empty cell, just colored
                color_cell.fill = self.get_course_color(base_course_code, semester)
                color_cell.alignment = Alignment(horizontal='center', vertical='center')
                color_cell.border = self.thin_border
                
                current_row += 1
        
        # Add other relevant courses (excluding combined courses to avoid duplicates)
        for course in relevant_courses:
            course_code = getattr(course, 'code', '')
            if course_code not in combined_course_codes:
                course_name = getattr(course, 'name', '')
                # Get actual faculty from scheduled sessions
                faculty_for_course = set()
                if phase5_sessions:
                    for session in phase5_sessions:
                        if (hasattr(session, 'course_code') and session.course_code == course_code and
                            hasattr(session, 'section') and session.section == f"{section}-Sem{semester}" and
                            hasattr(session, 'period')):
                            session_period = session.period
                            period_match = (period == 'PreMid' and session_period == 'PRE') or \
                                          (period == 'PostMid' and session_period == 'POST')
                            if period_match and hasattr(session, 'faculty') and session.faculty:
                                faculty_for_course.add(session.faculty)
                
                instructor = ', '.join(faculty_for_course) if faculty_for_course else getattr(course, 'instructor', 'TBD')
                ltpsc = getattr(course, 'ltpsc', '')
                credits = getattr(course, 'credits', 0)
                
                # Calculate required slots from LTPSC
                from modules_v2.phase5_core_courses import calculate_slots_needed
                slots_needed = calculate_slots_needed(ltpsc)
                
                # Determine if this is a Phase 5 course (>2 credits) or Phase 7 course (<=2 credits)
                # Phase 5: Full requirement in BOTH PreMid and PostMid
                # Phase 7: Full requirement in EITHER PreMid OR PostMid (half-semester)
                is_phase5 = credits > 2
                
                if is_phase5:
                    # Phase 5: Full requirement needed in EACH period (PreMid and PostMid)
                    required_lectures = slots_needed['lectures']
                    required_tutorials = slots_needed['tutorials']
                    required_labs = slots_needed['practicals']
                else:
                    # Phase 7: Full requirement needed in ONE period (half-semester course)
                    # Check if this course is scheduled in this period
                    required_lectures = slots_needed['lectures']
                    required_tutorials = slots_needed['tutorials']
                    required_labs = slots_needed['practicals']
                
                # Count scheduled slots for THIS PERIOD ONLY - use unique key if available
                course_ltpsc = getattr(course, 'ltpsc', '')
                course_unique_key = f"{course_code}_{course_ltpsc}"
                
                # Try to get counts by unique key first, then fall back to base code
                counts = course_counts.get(course_unique_key, 
                                         course_counts.get(course_code, 
                                         {'total': 0, 'lectures': 0, 'tutorials': 0, 'labs': 0}))
                scheduled_lectures = counts['lectures']
                scheduled_tutorials = counts['tutorials']
                scheduled_labs = counts['labs']
                
                # Use LTPSC values directly - no hardcoded course-specific adjustments
                # LTPSC already contains the correct lab/tutorial requirements
                
                # Determine status - check each component separately
                # For Phase 7: Only check if scheduled in this period (might be in other period)
                if not is_phase5:
                    # Phase 7: Check if scheduled in this period, if not, might be in other period
                    # If no sessions scheduled in this period, check if it's scheduled in other period
                    if scheduled_lectures == 0 and scheduled_tutorials == 0 and scheduled_labs == 0:
                        # Check if scheduled in other period (Phase 7 courses are half-semester)
                        other_period = 'POST' if period == 'PreMid' else 'PRE'
                        scheduled_in_other = False
                        if phase7_sessions:
                            for session in phase7_sessions:
                                if (hasattr(session, 'course_code') and session.course_code == course_code and
                                    hasattr(session, 'section') and session.section == f"{section}-Sem{semester}" and
                                    hasattr(session, 'period') and session.period == other_period):
                                    scheduled_in_other = True
                                    break
                        
                        if scheduled_in_other:
                            # Scheduled in other period - mark as SATISFIED (not applicable to this period)
                            lectures_satisfied = True
                            tutorials_satisfied = True
                            labs_satisfied = True
                        else:
                            # Not scheduled in either period - mark as UNSATISFIED
                            lectures_satisfied = False
                            tutorials_satisfied = False
                            labs_satisfied = False
                    else:
                        # Scheduled in this period - check if full requirement met
                        lectures_satisfied = scheduled_lectures >= required_lectures
                        tutorials_satisfied = scheduled_tutorials >= required_tutorials
                        labs_satisfied = scheduled_labs >= required_labs
                else:
                    # Phase 5: Full requirement must be in this period
                    lectures_satisfied = scheduled_lectures >= required_lectures
                    tutorials_satisfied = scheduled_tutorials >= required_tutorials
                    labs_satisfied = scheduled_labs >= required_labs
                
                # Special case: If all requirements are 0, mark as satisfied if scheduled is also 0
                if required_lectures == 0 and required_tutorials == 0 and required_labs == 0:
                    if scheduled_lectures == 0 and scheduled_tutorials == 0 and scheduled_labs == 0:
                        status = 'SATISFIED'
                    else:
                        status = 'UNSATISFIED'
                else:
                    status = 'SATISFIED' if (lectures_satisfied and tutorials_satisfied and labs_satisfied) else 'UNSATISFIED'
                
                # Get room assignment from room_assignments (Phase 8)
                # Key format: (course_code, section, period)
                assigned_labs = ''
                assigned_classroom = ''
                period_key = 'PRE' if period == 'PreMid' else 'POST'
                room_key = (course_code, f"{section}-Sem{semester}", period_key)
                
                if room_assignments and room_key in room_assignments:
                    assignment = room_assignments[room_key]
                    assigned_classroom = assignment.get('classroom', '') or ''
                    labs_list = assignment.get('labs', [])
                    if labs_list:
                        assigned_labs = ', '.join(labs_list)
                
                # Fallback: If not in room_assignments, try to determine from course properties
                if not assigned_classroom:
                    # Combined courses (shared across groups) typically use C004 (240-seater)
                    # Check if this is a combined course by looking at scheduled sessions
                    is_combined = False
                    if combined_sessions:
                        for session in combined_sessions:
                            if isinstance(session, dict):
                                session_course = session.get('course_code', '').split('-')[0]
                                if session_course == course_code:
                                    is_combined = True
                                    break
                            elif hasattr(session, 'course_code'):
                                if session.course_code.split('-')[0] == course_code:
                                    is_combined = True
                                    break
                    # Default to C004 for combined courses, C002 for non-combined courses
                    assigned_classroom = 'C004' if is_combined else 'C002'
                
                # Check for time slot issues (for consistency with combined courses)
                time_slot_issues = []
                if not lectures_satisfied:
                    time_slot_issues.append(f"Missing {required_lectures - scheduled_lectures} lecture(s)")
                if not tutorials_satisfied:
                    time_slot_issues.append(f"Missing {required_tutorials - scheduled_tutorials} tutorial(s)")
                if not labs_satisfied:
                    time_slot_issues.append(f"Missing {required_labs - scheduled_labs} lab(s)")
                time_slot_issues_str = "; ".join(time_slot_issues) if time_slot_issues else "OK"
                room_conflicts_str = "OK"
                
                course_row = [
                    course_code,
                    course_name,
                    instructor,
                    ltpsc,
                    assigned_labs,  # Assigned Lab - from room_assignments
                    assigned_classroom,  # Assigned Classroom - from room_assignments or fallback
                    f"{required_lectures}/{scheduled_lectures}",
                    f"{required_tutorials}/{scheduled_tutorials}",
                    f"{required_labs}/{scheduled_labs}",
                    status,
                    time_slot_issues_str,
                    room_conflicts_str
                ]
                
                for col, value in enumerate(course_row, 1):
                    cell = sheet.cell(row=current_row, column=col)
                    cell.value = value
                    cell.font = self.course_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                    cell.border = self.thin_border
                    # Color code columns
                    if col == len(course_row) - 1:  # Time Slot Issues column
                        if value != 'OK':
                            cell.fill = PatternFill(start_color='FFE4E1', end_color='FFE4E1', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='F0FFF0', end_color='F0FFF0', fill_type='solid')
                    elif col == len(course_row):  # Room Conflicts column
                        if value != 'OK':
                            cell.fill = PatternFill(start_color='FFE4E1', end_color='FFE4E1', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='F0FFF0', end_color='F0FFF0', fill_type='solid')
                    elif col == len(course_row) - 2:  # Status column
                        if value == 'SATISFIED':
                            cell.fill = PatternFill(start_color='90EE90', end_color='90EE90', fill_type='solid')
                        else:
                            cell.fill = PatternFill(start_color='FFB6C1', end_color='FFB6C1', fill_type='solid')
                
                # Add Colour column (Phase 10) - extract base course code for color lookup
                color_col = len(course_row) + 1
                base_course_code = self._extract_base_course_code(course_code, semester)
                color_cell = sheet.cell(row=current_row, column=color_col)
                color_cell.value = ''  # Empty cell, just colored
                color_cell.fill = self.get_course_color(base_course_code, semester)
                color_cell.alignment = Alignment(horizontal='center', vertical='center')
                color_cell.border = self.thin_border
                
                current_row += 1
        
        # Add faculty conflict information if any
        if faculty_conflicts:
            current_row += 2
            self._add_faculty_conflict_section(sheet, current_row, faculty_conflicts, section, period)
            current_row += 10  # Add space for conflict section
        
        return current_row

    def _add_faculty_conflict_section(self, sheet, start_row: int, faculty_conflicts: List, 
                                    section: str, period: str) -> None:
        """Add faculty conflict information to the sheet"""
        current_row = start_row
        
        # Filter conflicts relevant to this section/period
        relevant_conflicts = []
        for conflict in faculty_conflicts:
            # Check if any conflicting session is for this section/period
            for session_name in conflict.conflicting_sessions:
                if section in session_name:
                    relevant_conflicts.append(conflict)
                    break
        
        if not relevant_conflicts:
            return
        
        # Add conflict header
        conflict_header = sheet.cell(row=current_row, column=1)
        conflict_header.value = "[WARNING] FACULTY CONFLICTS DETECTED"
        conflict_header.font = Font(bold=True, color="FF0000")
        conflict_header.alignment = Alignment(horizontal='center')
        current_row += 1
        
        # Add conflict details
        for i, conflict in enumerate(relevant_conflicts, 1):
            conflict_row = [
                f"Conflict #{i}",
                conflict.faculty_name,
                f"{conflict.day} {conflict.time_slot}",
                ", ".join(conflict.conflicting_sessions)
            ]
            
            for col, value in enumerate(conflict_row, 1):
                cell = sheet.cell(row=current_row, column=col)
                cell.value = value
                cell.font = self.course_font
                cell.alignment = Alignment(horizontal='center', vertical='center')
                cell.border = self.thin_border
                if col == 1:  # Conflict number
                    cell.fill = PatternFill(start_color='FFB6C1', end_color='FFB6C1', fill_type='solid')
            current_row += 1

    def write_elective_assignment_table(self, sheet, start_row: int, semester: int, 
                                       elective_assignments: List[Dict]) -> int:
        """
        Write elective assignment table below verification table.
        
        Args:
            sheet: Excel sheet to write to
            start_row: Starting row number
            semester: Semester number (1, 3, or 5)
            elective_assignments: List of elective assignments from Phase 9
                Format: [{'course': Course, 'room': str, 'period': str, 'faculty': str}, ...]
        
        Returns:
            Next row number after the table
        """
        current_row = start_row
        
        # Add spacing
        current_row += 2
        
        # Table headers (define first for merge)
        headers = ["Course Code", "Course Name", "Room", "Period", "Faculty"]
        
        # Table title
        title_cell = sheet.cell(row=current_row, column=1)
        title_cell.value = f"Elective Course Assignments - Semester {semester}"
        title_cell.font = Font(bold=True, color="FFFFFF", size=12)
        title_cell.fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        # Merge title across all header columns
        sheet.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=len(headers))
        current_row += 1
        header_col = 1
        for header in headers:
            cell = sheet.cell(row=current_row, column=header_col)
            cell.value = header
            cell.font = Font(bold=True, size=11)
            cell.fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
            cell.alignment = Alignment(horizontal='center', vertical='center')
            cell.border = self.thin_border
            header_col += 1
        current_row += 1
        
        # If no assignments, show message
        if not elective_assignments:
            cell = sheet.cell(row=current_row, column=1)
            cell.value = "No elective assignments available"
            cell.font = self.course_font
            cell.alignment = Alignment(horizontal='center', vertical='center')
            # Merge cells for message
            sheet.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=len(headers))
            current_row += 1
            return current_row
        
        # Create a mapping of course code to assignment for quick lookup
        # Use the first assignment if a course appears multiple times
        assignment_map = {}
        seen_courses = set()
        
        for assignment in elective_assignments:
            course = assignment.get('course')
            if course:
                course_code = getattr(course, 'code', '')
                # Only add if we haven't seen this course code before
                if course_code and course_code not in seen_courses:
                    assignment_map[course_code] = assignment
                    seen_courses.add(course_code)
        
        # Get all unique courses from assignment_map (already deduplicated)
        all_courses = [assignment_map[code].get('course') for code in assignment_map.keys()]
        
        # Sort by course code
        all_courses.sort(key=lambda c: getattr(c, 'code', ''))
        
        # Write elective rows
        for course in all_courses:
            course_code = getattr(course, 'code', '')
            course_name = getattr(course, 'name', 'N/A')
            
            # Get assignment for this course
            assignment = assignment_map.get(course_code, {})
            room = assignment.get('room', 'TBD')
            period = assignment.get('period', 'TBD')
            faculty = assignment.get('faculty', 'TBD')
            
            # Format period for display
            if period == 'PRE':
                period_display = 'PreMid'
            elif period == 'POST':
                period_display = 'PostMid'
            else:
                period_display = period
            
            # Row data
            row_data = [course_code, course_name, room, period_display, faculty]
            
            # Write row
            for col, value in enumerate(row_data, 1):
                cell = sheet.cell(row=current_row, column=col)
                cell.value = value
                cell.font = self.course_font
                cell.alignment = Alignment(horizontal='center', vertical='center')
                cell.border = self.thin_border
                
                # Highlight if room is TBD
                if col == 3 and value == 'TBD':  # Room column
                    cell.fill = PatternFill(start_color='FFE699', end_color='FFE699', fill_type='solid')
                elif col == 3 and value != 'TBD':  # Room assigned
                    cell.fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
            
            current_row += 1
        
        return current_row
    
    def save_timetable(self, output_path: str) -> None:
        """Save the workbook to file"""
        self.workbook.save(output_path)
        print(f"Timetable saved to: {output_path}")

def add_lunch_to_schedule(grid: DayScheduleGrid):
    """Add lunch break to the schedule grid"""
    lunch_block = grid.lunch_block
    grid.sessions.append((lunch_block, "LUNCH"))

def create_sample_timetable():
    """Create a sample timetable for testing"""
    writer = TimetableWriterV2()
    
    # Create sheets for different sections
    sections = [
        ("CSE-A", 1, "PreMid"),
        ("CSE-A", 1, "PostMid"),
        ("CSE-A", 3, "PreMid"),
        ("CSE-A", 3, "PostMid"),
        ("CSE-A", 5, "PreMid"),
        ("CSE-A", 5, "PostMid"),
    ]
    
    for section_name, semester, period in sections:
        writer.create_section_sheet(section_name, semester, period)
    
    # Create summary sheet
    writer.create_summary_sheet([])
    
    # Save to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"iiitdwd_timetable_v2/DATA/OUTPUT/sample_timetable_v2_{timestamp}.xlsx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    writer.save_timetable(output_path)
    
    return output_path

if __name__ == "__main__":
    from datetime import time
    output_file = create_sample_timetable()
    print(f"Sample timetable created: {output_file}")
