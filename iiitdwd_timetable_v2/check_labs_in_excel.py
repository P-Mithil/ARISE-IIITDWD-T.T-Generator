"""
Quick check for lab assignments in Excel verification tables
"""

import openpyxl
import os
import sys
from collections import defaultdict

def check_labs_in_excel(excel_path):
    """Check if lab assignments appear in verification tables"""
    print("=" * 80)
    print("CHECKING LAB ASSIGNMENTS IN EXCEL")
    print("=" * 80)
    print()
    
    if not os.path.exists(excel_path):
        print(f"ERROR: File not found: {excel_path}")
        return
    
    wb = openpyxl.load_workbook(excel_path)
    sheet_names = [s for s in wb.sheetnames if s != "Summary"]
    
    courses_with_labs = defaultdict(list)
    courses_without_labs = []
    
    for sheet_name in sheet_names:
        sheet = wb[sheet_name]
        parts = sheet_name.split()
        section = parts[0]
        semester = int(parts[1].replace('Sem', ''))
        period = parts[2]
        
        # Find verification table
        verification_start_row = None
        for row_idx, row in enumerate(sheet.iter_rows(min_row=1, max_row=100, values_only=True), 1):
            if row and row[0] == "Code":
                verification_start_row = row_idx
                break
        
        if not verification_start_row:
            continue
        
        # Read headers
        headers = []
        header_row = sheet[verification_start_row]
        for cell in header_row:
            if cell.value:
                headers.append(cell.value)
        
        # Find lab column index
        lab_idx = None
        for idx, header in enumerate(headers):
            if header == "Assigned Lab":
                lab_idx = idx
                break
        
        if lab_idx is None:
            continue
        
        # Read verification table
        for row_idx in range(verification_start_row + 1, verification_start_row + 200):
            row = sheet[row_idx]
            if not row[0].value:
                break
            
            course_code = row[0].value
            if not course_code or course_code == "Code":
                continue
            
            # Get LTPSC to check if it has practicals
            ltpsc_idx = None
            for idx, header in enumerate(headers):
                if header == "LTPSC":
                    ltpsc_idx = idx
                    break
            
            has_practical = False
            if ltpsc_idx is not None and ltpsc_idx < len(row):
                ltpsc = row[ltpsc_idx].value
                if ltpsc:
                    parts = str(ltpsc).split('-')
                    if len(parts) >= 3:
                        try:
                            p_value = int(parts[2])
                            if p_value > 0:
                                has_practical = True
                        except:
                            pass
            
            if has_practical:
                lab_value = row[lab_idx].value if lab_idx < len(row) else None
                if lab_value:
                    lab_str = str(lab_value).strip()
                    if lab_str and lab_str != 'None' and lab_str != '':
                        lab_count = lab_str.count(',') + 1
                        courses_with_labs[course_code].append({
                            'section': section,
                            'semester': semester,
                            'period': period,
                            'labs': lab_str,
                            'count': lab_count
                        })
                    else:
                        courses_without_labs.append(f"{course_code} ({section} Sem{semester} {period})")
                else:
                    courses_without_labs.append(f"{course_code} ({section} Sem{semester} {period})")
    
    print("Courses with lab assignments:")
    for course_code, assignments in sorted(courses_with_labs.items()):
        print(f"  {course_code}: {len(assignments)} assignments")
        for assignment in assignments[:3]:
            print(f"    - {assignment['section']} Sem{assignment['semester']} {assignment['period']}: {assignment['labs']} ({assignment['count']} labs)")
        if len(assignments) > 3:
            print(f"    ... and {len(assignments) - 3} more")
    
    print()
    print("Courses with practicals but NO lab assignments:")
    if courses_without_labs:
        for course in courses_without_labs[:20]:
            print(f"  - {course}")
        if len(courses_without_labs) > 20:
            print(f"  ... and {len(courses_without_labs) - 20} more")
    else:
        print("  None - all practical courses have lab assignments!")
    
    print()
    print("=" * 80)
    if courses_without_labs:
        print(f"FAIL: {len(courses_without_labs)} practical courses missing lab assignments")
    else:
        print("PASS: All practical courses have lab assignments")
    print("=" * 80)

if __name__ == "__main__":
    output_dir = "DATA/OUTPUT"
    if not os.path.exists(output_dir):
        print(f"ERROR: Output directory not found: {output_dir}")
        sys.exit(1)
    
    excel_files = [f for f in os.listdir(output_dir) if f.startswith("IIITDWD_24_Sheets_v2_") and f.endswith(".xlsx")]
    if not excel_files:
        print("ERROR: No Excel files found in output directory")
        sys.exit(1)
    
    excel_files.sort(reverse=True)
    latest_file = os.path.join(output_dir, excel_files[0])
    
    print(f"Checking: {latest_file}")
    print()
    
    check_labs_in_excel(latest_file)




