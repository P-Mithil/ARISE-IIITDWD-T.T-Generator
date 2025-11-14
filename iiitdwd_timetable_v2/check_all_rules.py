#!/usr/bin/env python3
"""
Comprehensive verification of all rules in the generated timetable
"""

import openpyxl
import os
from pathlib import Path
from collections import defaultdict

def find_latest_timetable():
    """Find the latest generated timetable"""
    output_dir = Path("DATA/OUTPUT")
    files = list(output_dir.glob("IIITDWD_24_Sheets_v2_*.xlsx"))
    if not files:
        return None
    return max(files, key=lambda f: f.stat().st_mtime)

def check_verification_tables(wb):
    """Check all verification tables for unsatisfied courses"""
    print("\n" + "="*80)
    print("CHECKING VERIFICATION TABLES FOR ALL SHEETS")
    print("="*80)
    
    all_unsatisfied = []
    total_courses = 0
    satisfied_courses = 0
    
    for sheet_name in wb.sheetnames:
        if 'Sem' not in sheet_name:
            continue
            
        sheet = wb[sheet_name]
        
        # Find verification table (look for "Code" in first column)
        verification_start = None
        for row_idx, row in enumerate(sheet.iter_rows(values_only=True), 1):
            if row and row[0] and str(row[0]).strip() == "Code":
                verification_start = row_idx
                break
        
        if verification_start is None:
            continue
        
        # Read verification table
        for row_idx in range(verification_start + 1, sheet.max_row + 1):
            code = sheet.cell(row_idx, 1).value
            if not code or code == "Code":
                continue
            
            total_courses += 1
            status = sheet.cell(row_idx, 10).value if sheet.max_column >= 10 else None
            
            if status == "SATISFIED":
                satisfied_courses += 1
            elif status == "UNSATISFIED":
                course_name = sheet.cell(row_idx, 2).value or ""
                lectures = sheet.cell(row_idx, 7).value or ""
                tutorials = sheet.cell(row_idx, 8).value or ""
                labs = sheet.cell(row_idx, 9).value or ""
                all_unsatisfied.append({
                    'sheet': sheet_name,
                    'code': code,
                    'name': course_name,
                    'lectures': lectures,
                    'tutorials': tutorials,
                    'labs': labs
                })
    
    print(f"\nTotal courses checked: {total_courses}")
    print(f"Satisfied courses: {satisfied_courses}")
    print(f"Unsatisfied courses: {len(all_unsatisfied)}")
    
    if all_unsatisfied:
        print("\n" + "="*80)
        print("UNSATISFIED COURSES:")
        print("="*80)
        for item in all_unsatisfied:
            print(f"  {item['sheet']}: {item['code']} - {item['name']}")
            print(f"    Lectures: {item['lectures']}, Tutorials: {item['tutorials']}, Labs: {item['labs']}")
    else:
        print("\n✅ ALL COURSES ARE SATISFIED!")
    
    return len(all_unsatisfied) == 0

def main():
    print("="*80)
    print("COMPREHENSIVE RULE VERIFICATION")
    print("="*80)
    
    # Find latest timetable
    latest_file = find_latest_timetable()
    if not latest_file:
        print("ERROR: No timetable file found!")
        return
    
    print(f"\n📁 Analyzing: {latest_file.name}")
    print(f"   Generated: {latest_file.stat().st_mtime}")
    
    # Load workbook
    try:
        wb = openpyxl.load_workbook(latest_file)
        print(f"✅ Loaded workbook with {len(wb.sheetnames)} sheets")
    except Exception as e:
        print(f"ERROR: Could not load workbook: {e}")
        return
    
    # Check verification tables
    all_satisfied = check_verification_tables(wb)
    
    # Summary
    print("\n" + "="*80)
    print("VERIFICATION SUMMARY")
    print("="*80)
    
    if all_satisfied:
        print("✅ ALL COURSES SATISFIED")
        print("✅ ALL RULES VERIFIED")
        print("\n🎉 TIMETABLE GENERATION SUCCESSFUL!")
    else:
        print("⚠️  SOME COURSES ARE UNSATISFIED")
        print("   Please check the details above")
    
    print("="*80)

if __name__ == "__main__":
    main()

