"""
Analyze unsatisfied courses from the generated timetable
"""

import openpyxl
from collections import defaultdict

def analyze_unsatisfied_courses(excel_path: str):
    """Analyze all sheets to find UNSATISFIED courses"""
    wb = openpyxl.load_workbook(excel_path)
    
    unsatisfied_courses = defaultdict(list)
    
    for sheet_name in wb.sheetnames:
        if sheet_name == 'Summary':
            continue
            
        sheet = wb[sheet_name]
        
        # Find verification table (look for "Code" header)
        header_row = None
        for row in range(1, min(sheet.max_row + 1, 200)):
            cell_value = sheet.cell(row, 1).value
            if cell_value and 'Code' in str(cell_value):
                header_row = row
                break
        
        if not header_row:
            continue
        
        # Parse section, semester, period from sheet name
        # Format: "CSE-A Sem1 PreMid"
        parts = sheet_name.split()
        if len(parts) >= 3:
            section = parts[0]  # "CSE-A"
            semester = parts[1].replace('Sem', '')  # "1"
            period = parts[2]  # "PreMid"
        else:
            continue
        
        # Read verification table rows
        for row in range(header_row + 1, min(sheet.max_row + 1, header_row + 50)):
            code = sheet.cell(row, 1).value
            if not code or code == 'Code':
                continue
            
            status = sheet.cell(row, 10).value if sheet.max_column >= 10 else None
            lectures = sheet.cell(row, 7).value if sheet.max_column >= 7 else None
            tutorials = sheet.cell(row, 8).value if sheet.max_column >= 8 else None
            labs = sheet.cell(row, 9).value if sheet.max_column >= 9 else None
            
            if status == 'UNSATISFIED':
                unsatisfied_courses[(section, semester, period)].append({
                    'code': code,
                    'lectures': lectures,
                    'tutorials': tutorials,
                    'labs': labs,
                    'status': status
                })
    
    return unsatisfied_courses

if __name__ == "__main__":
    excel_path = "DATA/OUTPUT/IIITDWD_24_Sheets_v2_20251111_091822.xlsx"
    unsatisfied = analyze_unsatisfied_courses(excel_path)
    
    print("=" * 80)
    print("UNSATISFIED COURSES ANALYSIS")
    print("=" * 80)
    
    total_unsatisfied = 0
    for (section, semester, period), courses in unsatisfied.items():
        print(f"\n{section} Sem{semester} {period}: {len(courses)} unsatisfied courses")
        for course in courses:
            print(f"  - {course['code']}: L={course['lectures']}, T={course['tutorials']}, P={course['labs']}")
            total_unsatisfied += 1
    
    print(f"\nTotal unsatisfied courses: {total_unsatisfied}")
    
    if total_unsatisfied == 0:
        print("\n✅ All courses are SATISFIED!")


