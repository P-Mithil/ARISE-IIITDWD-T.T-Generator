#!/usr/bin/env python3
"""
Simple Verification Script - Check for Issues in Generated Timetable
No Unicode characters to avoid encoding issues
"""

import os
import sys
import openpyxl
from datetime import time
from collections import defaultdict

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def find_latest_excel_file():
    """Find the latest generated Excel file"""
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "DATA", "OUTPUT")
    if not os.path.exists(output_dir):
        return None
    
    excel_files = [f for f in os.listdir(output_dir) 
                   if f.startswith("IIITDWD_24_Sheets_v2_") and f.endswith(".xlsx")]
    if not excel_files:
        return None
    
    excel_files.sort(reverse=True)
    return os.path.join(output_dir, excel_files[0])

def check_time_range(start_time, end_time):
    """Check if time is within 9:00-18:00"""
    if start_time < time(9, 0) or end_time > time(18, 0):
        return False
    return True

def verify_timetable(excel_path):
    """Verify the generated timetable for issues"""
    print("=" * 80)
    print("TIMETABLE VERIFICATION REPORT")
    print("=" * 80)
    print(f"\nAnalyzing file: {excel_path}\n")
    
    if not os.path.exists(excel_path):
        print(f"ERROR: File not found: {excel_path}")
        return
    
    wb = openpyxl.load_workbook(excel_path)
    print(f"Total sheets: {len(wb.sheetnames)}")
    
    issues = []
    session_count = 0
    time_violations = []
    room_conflicts = defaultdict(list)
    faculty_conflicts = defaultdict(list)
    
    # Analyze each timetable sheet (skip summary)
    timetable_sheets = [s for s in wb.sheetnames if s != "Summary"]
    
    for sheet_name in timetable_sheets:
        ws = wb[sheet_name]
        
        # Extract section, semester, period from sheet name
        parts = sheet_name.split()
        if len(parts) < 3:
            continue
        
        section = parts[0]  # e.g., "CSE-A"
        semester = parts[1].replace("Sem", "")  # e.g., "1"
        period = parts[2]  # e.g., "PreMid"
        
        # Find all course cells (skip header rows)
        courses_by_time = defaultdict(list)
        
        for row in ws.iter_rows(min_row=3, max_row=100):
            day_cell = row[0]
            if not day_cell.value or not isinstance(day_cell.value, str):
                continue
            
            day = day_cell.value.strip()
            if day not in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]:
                continue
            
            # Check time slots in columns
            for col_idx in range(1, min(len(row), 20)):
                time_cell = row[col_idx]
                if not time_cell.value:
                    continue
                
                course_value = str(time_cell.value).strip()
                
                # Skip lunch, breaks
                if course_value in ["LUNCH", "Break(15min)", ""]:
                    continue
                
                # Try to extract time from header (row 2)
                header_cell = ws.cell(row=2, column=col_idx + 1)
                if not header_cell.value:
                    continue
                
                time_str = str(header_cell.value)
                # Parse time range (e.g., "09:00-10:30")
                if "-" in time_str:
                    try:
                        start_str, end_str = time_str.split("-")
                        start_h, start_m = map(int, start_str.split(":"))
                        end_h, end_m = map(int, end_str.split(":"))
                        start_time = time(start_h, start_m)
                        end_time = time(end_h, end_m)
                        
                        # Check time range
                        if not check_time_range(start_time, end_time):
                            time_violations.append({
                                'sheet': sheet_name,
                                'day': day,
                                'course': course_value,
                                'time': time_str
                            })
                        
                        # Track session
                        session_count += 1
                        courses_by_time[(day, time_str)].append({
                            'course': course_value,
                            'sheet': sheet_name
                        })
                    except:
                        pass
    
    # Check for conflicts
    for (day, time_slot), courses in courses_by_time.items():
        if len(courses) > 1:
            # Multiple courses at same time - might be intentional (combined classes)
            # But check if they're in same section
            sections_in_slot = set(c['sheet'].split()[0] for c in courses)
            if len(sections_in_slot) == 1:
                # Same section has multiple courses at same time - potential issue
                issues.append({
                    'type': 'multiple_courses_same_time',
                    'sheet': courses[0]['sheet'],
                    'day': day,
                    'time': time_slot,
                    'courses': [c['course'] for c in courses]
                })
    
    # Print summary
    print("\n" + "=" * 80)
    print("VERIFICATION SUMMARY")
    print("=" * 80)
    print(f"\nTotal sessions found: {session_count}")
    print(f"Total sheets analyzed: {len(timetable_sheets)}")
    print(f"\nTime violations (outside 9:00-18:00): {len(time_violations)}")
    if time_violations:
        print("\nTime violations:")
        for v in time_violations[:10]:
            print(f"  - {v['sheet']}: {v['course']} at {v['time']} on {v['day']}")
        if len(time_violations) > 10:
            print(f"  ... and {len(time_violations) - 10} more")
    
    print(f"\nPotential conflicts: {len(issues)}")
    if issues:
        print("\nIssues found:")
        for issue in issues[:10]:
            print(f"  - {issue['type']}: {issue['sheet']} - {issue['day']} {issue['time']}")
            print(f"    Courses: {', '.join(issue['courses'])}")
        if len(issues) > 10:
            print(f"  ... and {len(issues) - 10} more")
    
    # Overall status
    print("\n" + "=" * 80)
    if len(time_violations) == 0 and len(issues) == 0:
        print("STATUS: PASS - No critical issues found!")
    elif len(time_violations) == 0:
        print("STATUS: WARNING - Some potential conflicts found, but no time violations")
    else:
        print("STATUS: FAIL - Time violations found!")
    print("=" * 80)
    
    return len(time_violations) == 0 and len(issues) == 0

def main():
    """Main verification function"""
    excel_path = find_latest_excel_file()
    
    if not excel_path:
        print("ERROR: No Excel file found in DATA/OUTPUT directory")
        print("Please run generate_24_sheets.py first")
        return 1
    
    success = verify_timetable(excel_path)
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())

