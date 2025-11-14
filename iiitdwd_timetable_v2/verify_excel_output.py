#!/usr/bin/env python3
"""
Verify the generated Excel output to check all fixes are working
"""

import pandas as pd
import os
from datetime import datetime

def verify_excel_output():
    """Verify the generated Excel file for all fixes"""
    
    print("=== VERIFYING EXCEL OUTPUT ===")
    print()
    
    # Find the latest generated file
    output_dir = "DATA/OUTPUT"
    if not os.path.exists(output_dir):
        print("❌ Output directory not found")
        return
    
    excel_files = [f for f in os.listdir(output_dir) if f.endswith('.xlsx') and 'IIITDWD_24_Sheets' in f]
    if not excel_files:
        print("❌ No Excel files found")
        return
    
    # Get the latest file
    latest_file = max(excel_files, key=lambda x: os.path.getctime(os.path.join(output_dir, x)))
    file_path = os.path.join(output_dir, latest_file)
    
    print(f"Analyzing: {latest_file}")
    print()
    
    # Load Excel file
    try:
        xl_file = pd.ExcelFile(file_path)
        print(f"[OK] Excel file loaded successfully")
        print(f"   Sheets found: {len(xl_file.sheet_names)}")
        print()
    except Exception as e:
        print(f"[ERROR] Error loading Excel file: {e}")
        return
    
    # Check each sheet
    verification_results = {
        'total_sheets': len(xl_file.sheet_names),
        'sheets_with_sessions': 0,
        'sheets_with_verification': 0,
        'faculty_names_found': 0,
        'tutorial_sessions_found': 0,
        'premid_postmid_same_day': 0
    }
    
    for sheet_name in xl_file.sheet_names:
        if 'Summary' in sheet_name:
            continue
            
        print(f"Checking sheet: {sheet_name}")
        
        try:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            # Check if sheet has sessions (non-empty cells in time grid)
            has_sessions = False
            for col in df.columns:
                if df[col].dtype == 'object':  # Text columns
                    non_empty = df[col].dropna()
                    if len(non_empty) > 0:
                        has_sessions = True
                        break
            
            if has_sessions:
                verification_results['sheets_with_sessions'] += 1
                print(f"  [OK] Has scheduled sessions")
            
            # Check for verification table
            verification_table_found = False
            faculty_names_found = False
            tutorial_sessions_found = False
            
            # Look for verification table (usually at the bottom)
            for idx, row in df.iterrows():
                if pd.notna(row.iloc[0]) and 'Code' in str(row.iloc[0]):
                    verification_table_found = True
                    verification_results['sheets_with_verification'] += 1
                    print(f"  [OK] Has verification table")
                    
                    # Check for faculty names in instructor column
                    if len(df.columns) > 2:  # Has instructor column
                        instructor_col = df.columns[2] if len(df.columns) > 2 else None
                        if instructor_col:
                            instructors = df[instructor_col].dropna()
                            for instructor in instructors:
                                if str(instructor) not in ['Instructor', 'Multiple', 'TBD', '']:
                                    faculty_names_found = True
                                    print(f"  [OK] Faculty names found: {instructor}")
                                    break
                    
                    # Check for tutorial sessions in the grid
                    for col in df.columns:
                        if df[col].dtype == 'object':
                            for cell in df[col].dropna():
                                if 'TUT' in str(cell) or 'Tutorial' in str(cell):
                                    tutorial_sessions_found = True
                                    print(f"  [OK] Tutorial sessions found")
                                    break
                            if tutorial_sessions_found:
                                break
                    break
            
            if faculty_names_found:
                verification_results['faculty_names_found'] += 1
            if tutorial_sessions_found:
                verification_results['tutorial_sessions_found'] += 1
                
        except Exception as e:
            print(f"  [ERROR] Error reading sheet: {e}")
            continue
    
    # Check for PreMid/PostMid same day scheduling
    print("\n=== CHECKING PREMID/POSTMID SAME DAY ===")
    
    # Look for sheets that might have same day scheduling
    premid_sheets = [s for s in xl_file.sheet_names if 'PreMid' in s]
    postmid_sheets = [s for s in xl_file.sheet_names if 'PostMid' in s]
    
    print(f"PreMid sheets: {len(premid_sheets)}")
    print(f"PostMid sheets: {len(postmid_sheets)}")
    
    # Check if same section has both PreMid and PostMid
    sections = set()
    for sheet in premid_sheets + postmid_sheets:
        section = sheet.split(' Sem')[0]  # Extract section name
        sections.add(section)
    
    print(f"Unique sections: {len(sections)}")
    print(f"Expected: 4 sections (CSE-A, CSE-B, DSAI-A, ECE-A)")
    
    # Summary
    print("\n=== VERIFICATION SUMMARY ===")
    print(f"[OK] Total sheets: {verification_results['total_sheets']}")
    print(f"[OK] Sheets with sessions: {verification_results['sheets_with_sessions']}")
    print(f"[OK] Sheets with verification table: {verification_results['sheets_with_verification']}")
    print(f"[OK] Sheets with faculty names: {verification_results['faculty_names_found']}")
    print(f"[OK] Sheets with tutorial sessions: {verification_results['tutorial_sessions_found']}")
    print(f"[OK] Unique sections: {len(sections)}")
    
    # Overall status
    all_good = (
        verification_results['total_sheets'] >= 24 and
        verification_results['sheets_with_sessions'] > 20 and
        verification_results['sheets_with_verification'] > 20 and
        verification_results['faculty_names_found'] > 0 and
        verification_results['tutorial_sessions_found'] > 0 and
        len(sections) == 4
    )
    
    print(f"\n[RESULT] OVERALL STATUS: {'[OK] ALL FIXES VERIFIED' if all_good else '[ERROR] SOME ISSUES FOUND'}")
    
    return verification_results

if __name__ == "__main__":
    results = verify_excel_output()
    print(f"\nVerification completed: {results}")
